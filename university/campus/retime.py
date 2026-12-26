"""Second pass on an audited roster. Move time only, with separate student and teacher protections.

Every placement must be an option of the input. The registered set of
physical sections is fixed for each person. Optimizing a weighted sum of
person-specific peaks cannot improve a tail by deleting an applicant.
"""
from collections import Counter,defaultdict
from itertools import combinations
from time import monotonic

from ortools.sat.python import cp_model

from .audit import audit
from .choices import Instance,allowed,intersect
from .metrics import measure
from .protocol import SPEC,digest
from .schema import Invalid
from .solver import _resource_constraints


def _fixed(inst,prior,review,same_count=False):
    """Keep each roster, seat count, room and instructor team, including closed sections."""
    available=defaultdict(dict)
    for uid,person in inst.people.items():
        if not any(k in person for k in ("available","unavailable")):
            continue
        token=digest([person.get(k) for k in ("available","unavailable")])
        for sid in review["outcomes"][uid]["sections"]:
            available[sid][token]=person
    keep={}
    for sid,section in inst.sections.items():
        selected=prior["open"].get(sid)
        if selected is None:
            inst.by_section[sid]=[]
            continue
        start=inst.placements.get((sid,selected))
        if start is None:
            raise Invalid("The prior placement is not authorized")
        active=[]
        for x in inst.by_section[sid]:
            if x.opt!=selected:
                if section.get("occupied",0):
                    continue
                if same_count and len(start.events)!=len(x.events):
                    continue
                if (start.room,start.teachers,start.seats,start.contact)!=(x.room,x.teachers,x.seats,x.contact):
                    continue
                if any(not allowed(p,x.events) for p in available[sid].values()):
                    continue
            active.append(x)
            keep[x.key]=x
        inst.by_section[sid]=active
    inst.placements=keep


def _rosters(inst,review,stats):
    """Aggregate only exact equal section sets; keep distinct all-person and active counts."""
    for role in ("student","instructor"):
        labels=defaultdict(list)
        if role=="student":
            for uid,row in review["outcomes"].items():
                labels[tuple(sorted(row["sections"]))].append(uid)
        else:
            for uid,ids in review["taught"].items():
                labels[tuple(sorted(ids))].append(uid)
        data=stats[role]["people"]
        active=set(stats[role]["active_ids"])
        for ids,people in labels.items():
            old={(data[k]["peak"],data[k]["adjacent_high"]) for k in people}
            if len(old)!=1:
                raise Invalid("Different dated burdens require separate rosters")
            yield role,ids,len(people),sum(k in active for k in people),*old.pop()


def _peak(model,days,limit,opened):
    if not days:
        return 0
    loads=set()
    for rows in days.values():
        totals=Counter()
        for a,b,k,site,intensity in rows:
            totals[k]+=(b-a)*intensity
        loads.add(tuple(sorted(totals.items())))
    peak=model.new_int_var(0,limit,"individual peak")
    model.add_max_equality(peak,[sum(v*opened[k] for k,v in row) for row in sorted(loads)])
    return peak


def _adjacency(inst,model,days,limit,opened,linked):
    """Count only consecutive high classes, net of walking.

    A potential ordered pair contributes when both placements are open
    and no selected class is between them. A lower implication is sufficient
    because all such counts are upper bounded. The auditor computes the
    exact number independently from calendar dates, including short events.
    """
    high=SPEC["comfort"]["intensity_threshold"]
    gap=SPEC["comfort"]["adjacent_gap_minutes"]
    charges=Counter()
    for rows,repeats in Counter(tuple(sorted(row)) for row in days.values()).items():
        inst.check_time()
        intense=[r for r in rows if r[4]>=high]
        for (a,b,k,left,_),(c,d,j,right,_) in combinations(intense,2):
            if b>c or (k[0]==j[0] and k!=j):
                continue
            transit=0 if left==right else inst.travel.get(left,{}).get(right)
            if transit is None or not 0<=c-b-transit<=gap:
                continue
            middle=tuple(sorted({t for x,y,t,_,_ in rows if b<=x and y<=c}))
            if k in middle or j in middle:
                continue
            charges[k,j,middle]+=repeats
    terms=[]
    for key,count in charges.items():
        k,j,middle=key
        if key not in linked:
            var=model.new_bool_var("consecutive high meetings")
            model.add_bool_or([var,~opened[k],~opened[j],*(opened[q] for q in middle)])
            linked[key]=var
        terms.append(count*linked[key])
    if terms:
        model.add(sum(terms)<=limit)


def _quantile(model,groups,active,limit):
    """Nearest-rank P95 of repeated individual maxima. Never interpolate."""
    items=[(p,a if active else n) for p,n,a in groups if (a if active else n)]
    if not items:
        return 0
    q=model.new_int_var(0,limit,"active p95" if active else "all p95")
    over=[]
    for peak,n in items:
        if type(peak) is int:
            if peak:
                raise Invalid("Expected a zero-load fixed group")
            continue
        above=model.new_bool_var("above p95")
        model.add(peak<=q).only_enforce_if(~above)
        model.add(peak>=q+1).only_enforce_if(above)
        over.append(n*above)
    model.add(sum(over)<=sum(n for _,n in items)//20)
    return q


def _model(inst,prior,review,stats,weights,rest=False):
    _fixed(inst,prior,review,rest)
    model=cp_model.CpModel()
    opened={k:model.new_bool_var("placed") for k in inst.placements}
    _resource_constraints(model,inst,opened)
    for sid,old in prior["open"].items():
        model.add_exactly_one(opened[x.key] for x in inst.by_section[sid])
        for x in inst.by_section[sid]:
            model.add_hint(opened[x.key],int(x.opt==old))
    pairs=set()
    members=defaultdict(list)
    linked={}
    identical={}
    for role,ids,n,active,limit,adjacent in _rosters(inst,review,stats):
        inst.check_time()
        if ids not in identical:
            for left,right in combinations(ids,2):
                if (left,right) in pairs:
                    continue
                pairs.add((left,right))
                for x in inst.by_section[left]:
                    incompatible=[opened[y.key] for y in inst.by_section[right]
                                  if intersect(x.events,y.events,inst.travel)]
                    if incompatible:
                        model.add(opened[x.key]+sum(incompatible)<=1)
            days=defaultdict(list)
            for sid in ids:
                for x in inst.by_section[sid]:
                    for day,a,b,site,_,intensity in x.events:
                        days[day].append((a,b,x.key,site,intensity))
            peak=_peak(model,days,limit,opened)
            _adjacency(inst,model,days,adjacent,opened,linked)
            identical[ids]=(peak,limit,adjacent)
        peak,original,count=identical[ids]
        if (original,count)!=(limit,adjacent):
            raise Invalid("Inconsistent loads for identical attendee sets")
        members[role].append((peak,n,active))
    if rest:
        from .rest import protect
        protect(model,inst,opened,review,stats)
    maxima=[]
    percentiles=[]
    sums=[]
    ws,wt=weights
    for role,w,other in (("student",ws,len(inst.teachers)),("instructor",wt,len(inst.people))):
        values=members[role]
        maximum=model.new_int_var(0,stats[role]["all"]["peak"]["max"] or 0,"role maximum")
        model.add_max_equality(maximum,[0,*(p for p,n,a in values)])
        maxima.append(maximum)
        for k in ("all","active"):
            percentiles.append(w*_quantile(model,values,k=="active",stats[role][k]["peak"]["p95"] or 0))
        sums.append(w*max(1,other)*sum(p*n for p,n,a in values))
    worst=model.new_int_var(0,14400,"worst individual")
    model.add_max_equality(worst,maxima)
    moves=sum(1-opened[k,opt] for k,opt in prior["open"].items())
    settings=SPEC["comfort"]
    edges=sum(opened[k]*sum(a<settings["early"] or b>settings["late"] for _,a,b,*_ in x.events)
              for k,x in inst.placements.items())
    return model,opened,[("worst_individual",worst),("two_maxima",sum(maxima)),
                         ("weighted_p95",sum(percentiles)),("normalized_peaks",sum(sums)),
                         ("changed_sections",moves),("early_or_late_meetings",edges)]


def solve(doc,before,*,weights=(1,1),seconds=20,workers=1,memory_mib=768,seed=260901,rest=False):
    """A feasible initial solution is retained even when a subsequent stage times out."""
    start=monotonic()
    deadline=start+seconds
    if doc.get("history") or doc.get("incident") or list(weights) not in SPEC["comfort"]["weights"]:
        raise Invalid("Retime only a normal timetable with registered weights")
    raw=dict(mode="rest" if rest else "retime",workers=workers,seed=seed,memory_mib=memory_mib,seconds=seconds,
             weights=list(weights),status="UNKNOWN",stages=[],scope="fixed_enrollment",
             candidate_s=None,complete_search=False,plan=None)
    try:
        review=audit(doc,before)
        if not review.get("valid"):
            raise Invalid("An independently valid starting roster is required")
        elapsed=monotonic()-start
        if elapsed>seconds:
            raise TimeoutError("deadline reached while checking input")
        raw.update(plan=before,candidate_s=elapsed,status="FEASIBLE",initial_witness=True)
        stats=measure(doc,review)
        inst=Instance(doc,deadline=deadline)
        model,opened,stages=_model(inst,before,review,stats,weights,rest)
        raw.update(build_s=monotonic()-start,options=len(opened))
        for name,objective in stages:
            inst.check_time()
            model.minimize(objective)
            engine=cp_model.CpSolver()
            engine.parameters.max_time_in_seconds=max(.001,deadline-monotonic()-.1)
            engine.parameters.num_search_workers=workers
            engine.parameters.max_memory_in_mb=memory_mib
            engine.parameters.random_seed=seed
            result=engine.solve(model)
            phase=dict(name=name,status=engine.status_name(result),seconds=engine.wall_time,
                       branches=engine.num_branches,conflicts=engine.num_conflicts)
            raw["stages"].append(phase)
            if result in (cp_model.MODEL_INVALID,cp_model.INFEASIBLE):
                raise Invalid(model.validate() or "A fixed feasible incumbent was rejected by the retiming model")
            if result not in (cp_model.OPTIMAL,cp_model.FEASIBLE):
                break
            new={sid:opt for (sid,opt),v in opened.items() if engine.value(v)}
            candidate=dict(before,open=new)
            elapsed=monotonic()-start
            if elapsed>seconds:
                raise TimeoutError("deadline reached during decode")
            raw.update(plan=candidate,candidate_s=elapsed)
            phase.update(value=engine.value(objective),bound=engine.best_objective_bound)
            if result!=cp_model.OPTIMAL:
                break
            model.add(objective==phase["value"])
            model.clear_hints()
            for v in opened.values():
                model.add_hint(v,engine.value(v))
        else:
            raw.update(complete_search=True,status="OPTIMAL")
    except TimeoutError as e:
        raw["limit_reason"]=str(e)
    raw["runtime_s"]=monotonic()-start
    return raw
