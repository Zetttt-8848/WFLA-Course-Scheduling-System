"""Prepublication reassignment of whole, audited packages among equivalent requesters.

No meeting, facility, class size or staff allocation may change. The independent
ledger checker below also conserves every package within each eligibility type.
"""
from __future__ import annotations

from collections import Counter,defaultdict
from time import monotonic
from ortools.sat.python import cp_model

from .audit import audit
from .coverage_floor import resolution
from .protocol import cohort,digest
from .schema import Invalid

LABELS=("id","majors","year","disciplines")


def profile(person):
    # Neither identity nor reporting labels grant course access. Retain tags,
    # campus, exact request order, approvals, preferences, cohort and absences.
    return digest({k:v for k,v in person.items() if k not in LABELS})


def membership(person):
    majors=person.get("majors") or ["(unknown)"]
    year=str(person.get("year") or "(unknown)")
    return tuple([("campus",person.get("campus") or "(unknown)"),("year",year),
                  *(("major",name) for name in majors),
                  *(("major_year",name,year) for name in majors),
                  *(("discipline",d) for d in (person.get("disciplines") or ["(unknown)"]))])


def frozen(person):
    return any(person.get(k) for k in ("protected","locked_sections","incomplete","graduating","continued_sections"))


def verify(doc,before,after,*,protect=False,prior=None,review=None):
    """A valid timetable alone cannot establish that this was a resource-neutral exchange."""
    if doc.get("incident") or doc.get("history"):
        raise Invalid("Use incident recovery for started or disrupted terms")
    old=prior or audit(doc,before)
    new=review or audit(doc,after)
    if not old["valid"] or not new["valid"] or before["open"]!=after["open"]:
        raise Invalid("Changes to the timetable or an invalid input are not exchanges")
    for key in ("K","N","required","required_met","first_choices","approved_alternatives","occupancy"):
        if old[key]!=new[key]:
            raise Invalid("Enrollment, eligibility or service totals changed")
    claims=Counter()
    edits=[]
    entered=[]
    removed=[]
    people=cohort(doc)[0]
    for uid,person in people.items():
        a=before["assignments"][uid]
        b=after["assignments"][uid]
        if a==b:
            continue
        if protect or frozen(person):
            raise Invalid("Changed a protected recipient")
        key=profile(person)
        claims[key,digest(a)]+=1
        claims[key,digest(b)]-=1
        x=old["outcomes"][uid]["complete"]
        y=new["outcomes"][uid]["complete"]
        if x==y:
            raise Invalid("Exchange includes an avoidable reassignment")
        edits.append(uid)
        (removed if x else entered).append(uid)
    if any(claims.values()) or len(removed)!=len(entered):
        raise Invalid("A package moved out of its eligible request group")
    return dict(changed=len(edits),gained=len(entered),lost=len(removed),
                changed_ids_hash=digest(sorted(edits)),loss_ids_hash=digest(sorted(removed)),
                gain_ids_hash=digest(sorted(entered)),prior_below=sum(not x["threshold_met"] for x in old["groups"]),
                below=sum(not x["threshold_met"] for x in new["groups"]))


def _prepare(doc,prior):
    rows=defaultdict(lambda:defaultdict(lambda:[[],[]]))
    for uid,p in sorted(cohort(doc)[0].items()):
        kind=("fixed",) if frozen(p) else ("open",profile(p))
        passed=int(prior["outcomes"][uid]["complete"])
        rows[kind][membership(p)][passed].append(uid)
    return rows


def _model(rows):
    m=cp_model.CpModel()
    assignments={}
    counts=defaultdict(list)
    losses=[]
    variables=[]
    for kind,cells in rows.items():
        total=sum(len(yes) for no,yes in cells.values())
        n=sum(len(no)+len(yes) for no,yes in cells.values())
        can_switch=kind[0]=="open" and 0<total<n and len(cells)>1
        terms=[]
        for cell,(no,yes) in cells.items():
            size=len(no)+len(yes)
            if can_switch:
                count=m.new_int_var(max(0,total-(n-size)),min(size,total),"complete count")
                lost=m.new_int_var(0,len(yes),"complete students removed")
                m.add_max_equality(lost,[0,len(yes)-count])
                losses.append(lost)
                m.add_hint(count,len(yes))
                variables.append(count)
            else:
                count=len(yes)
            terms.append(count)
            assignments[kind,cell]=count
            for group in cell:
                counts[group].append((size,count))
        if can_switch:
            m.add(sum(terms)==total)
    if not counts:
        return None
    scale=resolution([sum(n for n,_ in terms) for terms in counts.values()])
    worst=m.new_int_var(0,scale,"minimum served share")
    under=[]
    for terms in counts.values():
        n=sum(size for size,_ in terms)
        count=m.new_int_var(0,n,"complete in reporting group")
        m.add(count==sum(k for size,k in terms))
        m.add(scale*count>=n*worst)
        miss=m.new_bool_var("group below threshold")
        m.add(100*count<95*n).only_enforce_if(miss)
        m.add(100*count>=95*n).only_enforce_if(miss.Not())
        under.append(miss)
    phases=[("worst_group_scaled",-worst),("groups_below",sum(under)),("complete_losses",sum(losses))]
    return m,assignments,variables,phases,scale


def _decode(rows,old,variables,solver):
    # Retaining min(old,new) complete recipients at each reporting-cell node
    # is attainable. Only a net excess and deficit require a pairwise swap.
    assigned=old["assignments"].copy()
    for kind,cells in rows.items():
        excess=[]
        missing=[]
        for key,(no,yes) in cells.items():
            delta=solver.value(variables[kind,key])-len(yes)
            if delta>0:
                missing.extend(no[:delta])
            elif delta<0:
                excess.extend(yes[delta:])
        for outgoing,incoming in zip(excess,missing,strict=True):
            assigned[outgoing],assigned[incoming]=assigned[incoming],assigned[outgoing]
    return dict(old,assignments=assigned)


def _rank(rows,variables,solver,scale):
    """Respect the complete lexicographic ordering even on a mid-stage time limit."""
    groups=defaultdict(Counter)
    losses=0
    for kind,cells in rows.items():
        for key,(no,yes) in cells.items():
            value=solver.value(variables[kind,key]) if solver is not None else len(yes)
            losses+=max(0,len(yes)-value)
            for g in key:
                groups[g]["K"]+=value
                groups[g]["N"]+=len(no)+len(yes)
    return (-min(scale*x["K"]//x["N"] for x in groups.values()),
             sum(100*x["K"]<95*x["N"] for x in groups.values()),losses)


def solve(doc,*,before,protect=False,seconds=20,seed=260901,workers=1,memory_mib=768):
    start=monotonic()
    if not before or doc.get("incident") or doc.get("history"):
        raise Invalid("An audited prepublication timetable without ongoing recovery is required")
    prior=audit(doc,before)
    if not prior["valid"]:
        raise Invalid("The original plan is invalid")
    elapsed=monotonic()-start
    log=dict(mode="exchange",seconds=seconds,seed=seed,workers=workers,memory_mib=memory_mib,
             protect=protect,stages=[],scope="fixed timetable and identical eligibility profiles",
             plan=None,status="UNKNOWN",candidate_s=None,complete_search=False)
    if elapsed>=seconds:
        return dict(log,runtime_s=elapsed,limit_reason="baseline audit used time budget")
    log.update(plan=before,candidate_s=elapsed,status="FEASIBLE")
    if protect or not prior["N"]:
        return dict(log,runtime_s=monotonic()-start,status="OPTIMAL",complete_search=True,
                    proof_type="fixed_complete_roster" if protect else "empty_roster")
    cells=_prepare(doc,prior)
    model,variables,hints,phases,scale=_model(cells)
    log.update(ratio_scale=scale,profiles=len(cells),variable_cells=len(hints),build_s=monotonic()-start)
    if not hints:
        return dict(log,runtime_s=monotonic()-start,status="OPTIMAL",complete_search=True,
                    proof_type="no_transferable_counts")
    best=_rank(cells,variables,None,scale)
    for label,obj in phases:
        remaining=seconds-(monotonic()-start)
        if remaining<=0:
            log["limit_reason"]="exchange time budget reached"
            break
        model.minimize(obj)
        solver=cp_model.CpSolver()
        solver.parameters.max_time_in_seconds=remaining
        solver.parameters.num_search_workers=workers
        solver.parameters.max_memory_in_mb=memory_mib
        solver.parameters.random_seed=seed
        status=solver.solve(model)
        stage=dict(name=label,status=solver.status_name(status),seconds=solver.wall_time,
                   branches=solver.num_branches,conflicts=solver.num_conflicts)
        log["stages"].append(stage)
        if status in (cp_model.MODEL_INVALID,cp_model.INFEASIBLE):
            raise Invalid(model.validate() or "The registered initial exchange is always feasible")
        if status not in (cp_model.FEASIBLE,cp_model.OPTIMAL):
            log["limit_reason"]="exchange unresolved"
            break
        stage.update(value=solver.value(obj),bound=solver.best_objective_bound)
        proposal=_decode(cells,before,variables,solver)
        rank=_rank(cells,variables,solver,scale)
        elapsed=monotonic()-start
        if elapsed>seconds:
            log["limit_reason"]="exchange decoding exceeded budget"
            break
        if rank<best:
            log.update(plan=proposal,candidate_s=elapsed)
            best=rank
        if status!=cp_model.OPTIMAL:
            break
        model.add(obj==solver.value(obj))
        model.clear_hints()
        for v in hints:
            model.add_hint(v,solver.value(v))
    else:
        log.update(status="OPTIMAL",complete_search=True)
    return dict(log,runtime_s=monotonic()-start)
