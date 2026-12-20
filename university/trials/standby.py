"""One pre-term schedule with interchangeable standby places for future cohorts.

The optimization is specific to the registered synthetic course structure,
not to any institution. Post-event IDs and requests are unavailable to it.
"""
from __future__ import annotations

from collections import Counter,defaultdict
from copy import deepcopy
from math import ceil,isfinite
from pathlib import Path
from time import monotonic

from ortools.sat.python import cp_model

from .archive import require
from ..campus.audit import audit
from ..campus.choices import Instance,minute,occurrence
from ..campus.matching import costs
from ..campus.physical import PhysicalModel
from ..campus.protocol import SPEC,cohort,digest
from ..campus.retention import loss
from ..campus.runner import read,peak_mib
from ..campus.schema import validate
from ..campus.solver import _decode,_seats,_resource_constraints

DESIGN=read(Path(__file__).with_name("reserve.json"))
ID=DESIGN["id"]
ARMS=tuple(DESIGN["arms"])
TRACKS=tuple(f"Track{j}" for j in range(4))
ELECTIVES=("Option0","Option1")
OVERFLOW=("ST-Elect-0","ST-Elect-1")


def ceiling(d):
    return ceil(len(cohort(d)[0])*SPEC["levels"]["heavy"]["new_share"])


def signature(p):
    """Canonical template. Programme/pace/choice order affect reports, not eligibility."""
    q=deepcopy(p)
    for key in ("id","majors","year","graduating","disciplines","preferences"):
        q.pop(key,None)
    require(set(q.get("tags",()))<={"priority"} and set(q.get("features",()))<={"step_free"},
            "Unmodelled qualification in prospective template")
    # A place for a person without the reserved tag who needs accessible
    # facilities is sufficient for either kind of future student in this panel.
    q.update(tags=[],features=["step_free"])
    for r in q["requests"]:
        r["courses"]=sorted(r["courses"])
        r.pop("primary",None)
    return q


def track(p):
    r=p["requests"]
    require(len(r)==3 and [z["id"] for z in r]==["R1","R2","R3"] and
            r[0]["courses"] in (["Core"],["Gen"]) and len(r[1]["courses"])==1 and
            r[1]["courses"][0] in TRACKS and sorted(r[2]["courses"])==list(ELECTIVES) and
            all(z.get("count",1)==1 for z in r),"Incompatible study structure")
    return r[1]["courses"][0]


def templates(doc):
    require(doc["evidence_type"]=="synthetic" and not doc.get("history") and not doc.get("incident"),
            "Standby study needs an initial artificial panel")
    require(all(not s.get("excludes_tags") and not s.get("requires_tags") and
                set(s.get("reserves",{}))<={"priority"} for s in doc["sections"]),
            "Additional tags require a new design")
    profiles={}
    for p in cohort(doc)[0].values():
        k=track(p)
        q=signature(p)
        require(profiles.setdefault(k,q)==q,"Non-equivalent future request support")
    require(set(profiles)==set(TRACKS),"Incomplete support")
    return {k:dict(profiles[k],id="prospective-"+k,majors=["prospective"],disciplines=[k],
                   year="prospective") for k in TRACKS}


def duration(doc,pattern):
    return sum(len(occurrence(s,doc["calendar"]))*(minute(s["end"])-minute(s["start"]))
               for s in doc["patterns"][pattern])


def redesign(original,arm):
    """Broaden timing only, then separately price new classes at the robust floor."""
    require(arm in ARMS and original["provenance"]["study"]=="policy-grid-v1","Wrong design")
    templates(original)
    d=deepcopy(original)
    h=ceiling(original)
    minutes={key:duration(d,key) for key in d["patterns"]}
    size=d["provenance"]["cohort_size"]
    require(len(d["students"])==4*size and h>1,"Wrong cohort and buffer sizes")
    originals=set()
    for s in list(d["sections"]):
        sid=s["id"]
        originals.add(sid)
        seen={(r["pattern"],r["room"],tuple(r["teachers"]),r["capacity"]) for r in s["options"]}
        for anchor in list(s["options"]):
            for k,v in minutes.items():
                key=(k,anchor["room"],tuple(anchor["teachers"]),anchor["capacity"])
                if v<minutes[anchor["pattern"]] or key in seen:
                    continue
                seen.add(key)
                s["options"].append(dict(anchor,id="rotate-"+anchor["id"]+"-"+k,pattern=k))
        if arm!="standby":
            continue
        extra=h-1 if s["course"] in TRACKS else h-8 if sid=="Core-A" or s["course"] in ELECTIVES else 0
        if extra<=0:
            continue
        clone={**s,"id":"ST-"+sid,"options":[dict(o,capacity=extra) for o in s["options"]]}
        clone.pop("reserves",None)
        clone.pop("occupied",None)
        if "link" in s:
            clone["link"]="ST-"+s["link"]
        d["sections"].append(clone)
    require(originals=={"Core-A","Core-B","Elect-0","Elect-1",
                        *(prefix+str(i) for prefix in ("B","L") for i in range(4))},"Unregistered classes")
    if h>8 and arm=="standby":
        d.setdefault("seat_pools",[]).append(dict(id="standby-electives",sections=list(OVERFLOW),
                                                 capacity=h-8,max_open=1,source=ID))
    d["provenance"].update(advance=dict(design=digest(DESIGN),intervention=arm,H=h,
        resource_change="extra_authorized_sections" if arm=="standby" else "timing_options_only"))
    validate(d)
    return d


def check_menu(original,new,arm):
    """Independently compare capacities, instructor/room authority and calendar."""
    h=ceiling(original)
    alt={k:v for k,v in new.items() if k not in ("provenance","sections","seat_pools")}
    require(alt=={k:v for k,v in original.items() if k not in ("provenance","sections","seat_pools")},
            "Resource, registration or requirement drift")
    old={s["id"]:s for s in original["sections"]}
    by={s["id"]:s for s in new["sections"]}
    require(len(by)==len(new["sections"]) and old.keys()<=by.keys(),"Missing class")
    targets={k:h-1 for k,s in old.items() if s["course"] in TRACKS}
    if h>8:
        targets.update({k:h-8 for k in ("Core-A","Elect-0","Elect-1")})
    if arm!="standby":
        targets={}
    require(by.keys()-old.keys()=={"ST-"+k for k in targets},"Extra classes")
    permits=list(original.get("seat_pools",[]))
    if h>8 and targets:
        permits.append(dict(id="standby-electives",sections=list(OVERFLOW),capacity=h-8,max_open=1,source=ID))
    require(new.get("seat_pools",[])==permits,"Changed reserve pool")
    minutes={k:duration(original,k) for k in original["patterns"]}
    for sid,s in by.items():
        key=sid.removeprefix("ST-")
        anchor=old[key]
        correct={k:v for k,v in anchor.items() if k!="options"}
        if key==sid:
            require(all(o in s["options"] for o in anchor["options"]),"Original option missing")
        else:
            correct.update(id=sid)
            correct.pop("occupied",None)
            correct.pop("reserves",None)
            if "link" in correct:
                correct["link"]="ST-"+correct["link"]
        require(correct=={k:v for k,v in s.items() if k!="options"},"Changed enrolment policy")
        for o in s["options"]:
            require(any(o==dict(a,id=o["id"],pattern=o["pattern"],capacity=(
                        a["capacity"] if key==sid else targets[key])) and
                        minutes[o["pattern"]]>=minutes[a["pattern"]] for a in anchor["options"]),
                    "Unauthorized staffing, move, size or contact reduction")


def lower_bound(d):
    """Minimum extra component seats for arbitrary mixes with no movement at all."""
    students=cohort(d)[0]
    demand=Counter(track(p) for p in students.values())
    supply=Counter()
    for s in d["sections"]:
        if s["id"].startswith("ST-"):
            continue
        key="Electives" if s["course"] in ELECTIVES else s["course"]
        supply[key,s["component"]]+=max(o["capacity"] for o in s["options"])-s.get("occupied",0)
    parts={}
    for (k,c),seats in sorted(supply.items()):
        n=demand[k] if k in TRACKS else len(students)
        parts[k+"-"+c]=max(0,n+ceiling(d)-seats)
    return dict(units=parts,seats=sum(parts.values()),classes=sum(v>0 for v in parts.values()))


def common(allocation):
    return tuple(allocation[k][0]["sections"][0] for k in ("R1","R3"))


def choose_tickets(engine,prospects,count):
    out=[]
    for group,menu in prospects.items():
        allocated=[route.allocation for n,route in menu for _ in range(engine.value(n))]
        require(len(allocated)==count,"Prospective count drift")
        out.append(sorted(allocated,key=common))
    return [dict(zip(TRACKS,v,strict=True)) for v in zip(*out,strict=True)]


def authorize(model,inst,opened,graph,usage,profiles):
    """Link one shared pair of core and elective seats to four alternative tracks."""
    h=ceiling(inst.raw)
    goal=model.new_int_var(0,h,"interchangeable standby places")
    if inst.raw["provenance"]["advance"]["intervention"]=="rotations":
        model.add(goal<=1)
    charged=[opened[x.key] for sid in OVERFLOW for x in inst.by_section.get(sid,())]
    if charged:
        model.add(sum(charged)<=1)
    prospects={}
    pairs=set()
    flows={}
    for k in TRACKS:
        p=profiles[k]
        rows=[]
        incoming=defaultdict(list)
        common_totals=defaultdict(list)
        for route in graph.routes(p["id"],person=p,must_complete=True):
            n=model.new_int_var(0,h,"standby")
            graph.bind(p,route,n,h)
            rows.append((n,route))
            for placement in route.choices:
                incoming[placement.sec].append(([],n))
            pair=common(route.allocation)
            common_totals[pair].append(n)
            pairs.add(pair)
        model.add(sum(n for n,r in rows)==goal)
        prospects[k]=rows
        flows[k]=common_totals
        scenario=defaultdict(list,{sid:usage[sid]+incoming[sid] for sid in inst.sections})
        _seats(model,inst,opened,scenario)
    for pair in sorted(pairs):
        target=sum(flows[TRACKS[0]][pair])
        for k in TRACKS[1:]:
            model.add(sum(flows[k][pair])==target)
    return goal,prospects


def build(inst,plan,profiles):
    model=cp_model.CpModel()
    opened={key:model.new_bool_var("placed") for key in inst.placements}
    _resource_constraints(model,inst,opened)
    graph=PhysicalModel(inst,model,opened)
    usage=defaultdict(list)
    grouped=[]
    preferred=[]
    moves=[]
    for members in inst.groups(match_before=True):
        uid=members[0]
        p=inst.people[uid]
        cap=len(members)
        opts=[]
        for r in graph.routes(uid,must_complete=True):
            x=model.new_int_var(0,cap,"incumbent")
            graph.bind(p,r,x,cap)
            opts.append((x,r))
            preferred.append(x*r.preferred)
            for z in r.choices:
                usage[z.sec].append((p.get("tags",[]),x))
        model.add(sum(x for x,r in opts)==cap)
        grouped.append((members,opts))
        moves.extend(costs(model,members,opts,plan["assignments"]))
    _seats(model,inst,opened,usage)
    goal,prospects=authorize(model,inst,opened,graph,usage,profiles)
    adjustments=[]
    additional=[]
    prior=plan["open"]
    for sid,section in inst.sections.items():
        value=(1-opened[sid,prior[sid]] if sid in prior else
               sum(opened[x.key] for x in inst.by_section[sid]))
        adjustments.append(value)
        if sid.startswith("ST-"):
            additional.append(value)
    minutes=sum(opened[k]*z.contact*len(z.teachers) for k,z in inst.placements.items())
    stages=[("future_slots",-goal),("additional_openings",sum(additional)),
            ("section_changes",sum(adjustments)),("assignment_changes",sum(moves)),
            ("first_choices",-sum(preferred)),("instruction_minutes",minutes)]
    return model,opened,grouped,goal,prospects,stages


class Keeper(cp_model.CpSolverSolutionCallback):
    def __init__(self,inst,model_data,start,log):
        super().__init__()
        self.inst=inst
        self.data=model_data
        self.start=start
        self.log=log
        self.saves=0

    def record(self,engine):
        _,opened,grouped,goal,prospects,_=self.data
        plan=_decode(self.inst,engine,opened,grouped)
        slots=choose_tickets(engine,prospects,engine.value(goal))
        t=monotonic()-self.start
        if t<=self.log["seconds"]:
            self.log.update(plan=plan,tickets=slots,status="FEASIBLE",candidate_s=t,carried=False)
            self.saves+=1

    def on_solution_callback(self):
        if monotonic()>=self.inst.deadline:
            self.stop_search()
        else:
            self.record(self)


def prepare(d,before,manifest):
    """Prepare using only pre-term profiles. Fall back to a re-audited original on failure."""
    t=monotonic()
    origin=dict(before,input_hash=digest(d))
    valid=audit(d,origin)
    require(valid["valid"],"Original plan invalid under new terms")
    limits=manifest["limits"]
    log=dict(mode="prospective",**limits,seed=manifest["seed"],status="PRIOR_ONLY",
             candidate_s=monotonic()-t,plan=origin,carried=True,complete_search=False,
             stages=[],tickets=[],scope="all_incumbents_complete")
    try:
        inst=Instance(d,before=origin,deadline=t+limits["seconds"])
        inst.match_before=True
        data=build(inst,origin,templates(d))
        model,opened,grouped,goal,_,stages=data
        log.update(build_s=monotonic()-t,groups=len(grouped),routes=sum(len(v) for g,v in grouped),
                   options=len(opened))
        for label,obj in stages:
            if type(obj) is int:
                continue
            inst.check_time()
            remain=inst.deadline-monotonic()-.35
            if remain<.01:
                raise TimeoutError("no time for next objective")
            model.minimize(obj)
            engine=cp_model.CpSolver()
            opts=engine.parameters
            opts.max_time_in_seconds=remain
            opts.max_memory_in_mb=limits["memory_mib"]
            opts.num_search_workers=limits["workers"]
            opts.random_seed=manifest["seed"]
            monitor=Keeper(inst,data,t,log)
            status=engine.solve(model,monitor)
            phase=dict(name=label,status=engine.status_name(status),seconds=engine.wall_time,
                       bound=engine.best_objective_bound,branches=engine.num_branches,conflicts=engine.num_conflicts)
            if not isfinite(phase["bound"]):
                phase["bound"]=None
            log["stages"].append(phase)
            require(status!=cp_model.MODEL_INVALID,"Invalid standby CP model")
            if status not in (cp_model.OPTIMAL,cp_model.FEASIBLE):
                break
            monitor.record(engine)
            phase.update(value=engine.value(obj),saved=monitor.saves)
            if status!=cp_model.OPTIMAL or monotonic()>inst.deadline or log["carried"]:
                break
            model.add(obj==phase["value"])
            model.clear_hints()
            for i,val in enumerate(engine.response_proto.solution):
                model.add_hint(model.get_int_var_from_proto_index(i),val)
        else:
            log.update(status="OPTIMAL",complete_search=True)
    except TimeoutError as e:
        log.update(limit_reason=str(e))
    log.update(runtime_s=monotonic()-t,peak_mib=peak_mib())
    return log


def activate(plan,people,tickets,doc):
    """A fixed incoming order gets a prefix, without reassigning any previous student."""
    assignments=plan["assignments"].copy()
    for person,ticket in zip(people,tickets[:len(people)],strict=True):
        uid=person["id"]
        require(uid not in assignments,"Ticket would overwrite a person")
        assignments[uid]=ticket[track(person)]
    return dict(input_hash=digest(doc),open=plan["open"],assignments=assignments)


def certify(d,before,plan,tickets):
    """Check normal and each pure-world allocation without reading solver variables.

    The private track seats in a mixed world are subsets of the corresponding
    pure allocations. Shared core/elective identities agree slot by slot. Removing
    entries cannot violate any lower limit, because the incumbent-only plan meets
    them without a prospect. No aggregate seat pool spans two private track types.
    """
    normal=audit(d,plan)
    require(normal["valid"] and not loss(d,before,plan),"Invalid normal service")
    old=audit(d,dict(before,input_hash=digest(d)))
    require(old["valid"] and all(normal["outcomes"][u]["complete"] for u,v in old["outcomes"].items()
            if v["complete"]),"Original completion lost")
    h=ceiling(d)
    bound=lower_bound(d)
    n=len(tickets)
    require(n<=h and (not n or normal["N"]==normal["K"]),"Standby cannot replace actual requests")
    pools=d.get("seat_pools",[])
    require(all(set(pool["sections"])<=set(OVERFLOW) for pool in pools),"Shared cross-track pool")
    pure={}
    for t in tickets:
        require(set(t)==set(TRACKS) and len({common(a) for a in t.values()})==1,"Inconsistent shared seats")
    if n:
        profiles=templates(d)
        for k in TRACKS:
            expanded=deepcopy(d)
            prospective=[dict(profiles[k],id=f"probe-{k}-{j}") for j in range(n)]
            expanded["students"].extend(prospective)
            expanded["population"]["enrolled_count"]+=n
            validated=audit(expanded,activate(plan,prospective,tickets,expanded))
            require(validated["valid"] and validated["K"]==validated["N"]==normal["N"]+n,
                    "One or more standby slots are infeasible")
            pure[k]=digest(validated["outcomes"])
    new={sid:cell for sid,cell in normal["occupancy"].items() if sid.startswith("ST-")}
    used=sum(cell["capacity"] for cell in new.values())
    if n==h:
        require(used>=bound["seats"] and len(new)>=bound["classes"],"Resource counterexample")
    postings=plan["open"]
    edits=sum(before["open"].get(s)!=postings.get(s) for s in set(before["open"])|set(postings))
    moved=sum(before["assignments"][u]!=y for u,y in plan["assignments"].items())
    def hours(a):
        return sum(e[2]-e[1] for teacher in a["taught"].values() for sid in teacher for e in a["events"][sid])
    return dict(H=h,certified=n,pure=pure,edit_count=edits,incumbent_moves=moved,
                new_sections=len(new),new_component_seats=used,
                vacant_on_new=sum(x["capacity"]-x["assigned"] for x in new.values()),
                empty_on_new=sum(x["assigned"]==0 for x in new.values()),
                roster_teaching_minutes=hours(normal),extra_teaching_minutes=hours(normal)-hours(old),
                original_first=old["first_choices"],lower_seats=bound["seats"],lower_classes=bound["classes"],
                original_K=old["K"],original_N=old["N"],prior_open=len(before["open"]))


def fits(d,people,tickets):
    if len(people)>len(tickets):
        return False
    profiles=templates(d)
    return all(signature(p)==signature(profiles[track(p)]) for p in people)
