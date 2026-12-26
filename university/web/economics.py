"""Read-only, audited ECON incident replay. Never reads or replaces the active local workspace."""
from __future__ import annotations

from functools import lru_cache

from ..campus.protocol import digest
from ..campus.runner import read
from ..policies.berkeley_staff import credits
from ..berkeley import headroom_run as room, cancel_run as cancel, burden_run as burden
from ..berkeley.burden_check import check as burden_check
from ..berkeley.cancel_audit import Replay, criteria
from ..berkeley.econ_check import resources
from ..berkeley.econ_follow import grid
from ..berkeley.econ_grid import evidence, DESIGN
from ..berkeley.headroom_check import certify


@lru_cache(maxsize=1)
def catalog():
    earlier=read(cancel.PRIOR)
    scenarios={case["scenario_id"]:(case,variants["protected"]) for case,variants in grid(earlier)}
    setup=read(cancel.FOLDER/"manifest.json")
    manifest=read(cancel.FOLDER/"checks.json")
    if (setup["inputs"]!=cancel.registration() or digest([manifest["files"],setup])!=manifest["seal"] or
            set(manifest["files"])!=set(scenarios) or manifest["seal"]!=room.CFG["prior"]):
        raise ValueError("Different published experiment")
    paid=read(room.ARCHIVE)
    personal=read(burden.ARCHIVE)
    if (digest(paid["result"])!=paid["hash"] or paid["result"]["inputs"]!=room.registration()
            or digest(personal["payload"])!=personal["hash"]
            or personal["payload"]["header"]["inputs"]!=burden.identity(paid)):
        raise ValueError("Changed comfort or additional approval archive")
    versions=dict(protected=earlier["hash"],cancel=manifest["seal"],approval=paid["hash"],
                  balance=personal["hash"])
    modes={p["tag"]:p for p in paid["result"]["panels"]}
    guarded={p["tag"]:p for p in personal["payload"]["panels"]}
    if set(scenarios)!=set(modes) or set(modes)!=set(guarded):
        raise ValueError("Missing scenarios")
    return scenarios,setup,manifest,modes,guarded,versions


@lru_cache(maxsize=3)
def context(tag):
    cases,head,manifest,modes,guarded,_=catalog()
    if tag not in cases:
        raise ValueError("Not an observed scenario")
    case,source=cases[tag]
    blob=read(cancel.FOLDER/(tag+".json"))
    container=blob["payload"]
    if blob["hash"]!=manifest["files"][tag] or digest(container)!=blob["hash"]:
        raise ValueError("Cancellation file does not agree with registry")
    cancel.verify_case(case,source,head,container,full=False)
    room.validate(case,source,container,modes[tag],False)
    data=guarded[tag]
    if data["input"]!=digest(modes[tag]) or [v[0] for v in data["runs"]]!=head["inputs"]["ccns"]:
        raise ValueError("Incorrect comfort comparison")
    audit=Replay(case,source)
    return audit,dict(container["runs"]),{r[0]:r[1:] for r in modes[tag]["runs"]},dict(data["runs"])


def changes(audit,ccn,places,assignment):
    return {i:(places[i][assignment[i]] if i in assignment else "") for i in sorted(audit.affected[ccn])}


def classrooms(audit,identifiers):
    labels=evidence()[0]
    events=resources(audit.case["policy"])[0]
    teaching={r["ccn"]:r["staff_keys"] for r in credits() if r["pool"]=="econ"}
    out={}
    for k in sorted(identifiers):
        item=labels[k]
        m=item["meetings"][0]
        times=events[k]
        out[k]=dict(ccn=k,course=item["course"],kind=item["component"],section=item["section"],
               parent=item["parent"],room=m["room"],days=m["days"],start=m["start"],instruction=times[0][1],
               end=times[0][2],dates=[p[0] for p in times],source=item["source"],accessed=item["retrieved_utc"],
               limit=item["displayed"]["limit"],ceiling=audit.caps[k],held=audit.use[k],teaching=teaching[k])
    return out


def exposed_routes(audit,i,key):
    if not key:
        return None
    ids,loads=audit.routes[audit.cohort[i][1]][key]
    return dict(labels=key,sections=ids,loads=loads)


def outcome(audit,ccn,mode,patch,score,time):
    hit=audit.affected[ccn]
    selected=sorted(set(patch)|hit,key=lambda i:(i not in hit,i))
    ids={ccn}
    rows=[]
    for i in selected:
        sid,group,_=audit.cohort[i]
        old=exposed_routes(audit,i,audit.plan[i])
        current=exposed_routes(audit,i,patch[i])
        for state in (old,current):
            if state:
                ids.update(state["sections"])
        rows.append(dict(sid=sid,group=list(group),before=old,now=current,direct=i in hit))
    if (sum(v["direct"] and v["now"] is not None for v in rows)!=score["recovered"]
            or len(hit)!=sum(v["direct"] for v in rows)):
        raise ValueError("Individual and reconstructed totals disagree")
    awards=score.get("use_increment",{})
    result=dict(mode=mode,K=score["K"],recovered=score["recovered"],changes=rows,
           additions=awards,extra=sum(awards.values()),elapsed=time,newly_served=score.get("new_complete",0),
           moved=score.get("unrelated_moved",0),lost=score.get("new_losses",0),
           peak_worse=(score["paired"]["peak"][1] if "paired" in score else score["peak_worse"]),
           adjacent_worse=(score["paired"]["adjacent"][1] if "paired" in score else score["adjacent_worse"]),
           workload_p95=score["student_p95"],teaching_p95=score["instructor_p95"],
           below=score["below"],worst=score["worst"],worst_N=score["worst_N"],worst_K=score["worst_K"],
           assignment_hash=score["assignment_hash"],hard_violations=score["hard_violations"])
    return result,ids


@lru_cache(maxsize=8)
def project(tag,ccn,p):
    cases,_,_,_,_,versions=catalog()
    if tag not in cases or p not in (95,100):
        raise ValueError("Unsupported example")
    audit,original,expansion,protected=context(tag)
    if ccn not in original:
        raise ValueError("Not a canceled discussion")
    proposals=[]
    ids=set()
    for name,entry in zip(cancel.CFG["methods"],original[ccn],strict=True):
        changeset=cancel.unpack(entry[0],audit.case["N"])
        score=audit.inspect(ccn,name,changeset)
        if digest([score,criteria(score,entry[-1])])!=entry[2]:
            raise ValueError("Unverified restored registrations")
        view,sections=outcome(audit,ccn,name,changeset,score,entry[-1])
        proposals.append(view)
        ids.update(sections)
    schedule,_,seal,_,elapsed=expansion[ccn]
    report,places,free,cap=certify(audit,ccn,schedule,room.CFG["targets"],details=True)
    if digest(report)!=seal:
        raise ValueError("Wrong registration cost")
    selected=dict(schedule[str(p)])
    score=report["scores"][str(p)]
    repair=changes(audit,ccn,places,selected)
    view,sections=outcome(audit,ccn,"approval",repair,score,elapsed)
    proposals.append(view)
    ids.update(sections)
    for j,policy in enumerate(burden.CFG["policies"]):
        row=protected[ccn][burden.CFG["targets"].index(p)*2+j]
        new=burden.patch(selected,row[0])
        result=burden_check(audit,ccn,selected,new,(places,free,cap),policy)
        if digest(result)!=row[2] or digest(burden.vector(result))!=digest(row[1]):
            raise ValueError("Unverified workload comparison")
        view,sections=outcome(audit,ccn,policy,changes(audit,ccn,places,new),result,row[-1])
        view.update(primary_before=result["starting_cost"][0],primary_after=result["cost"][0],
                    shifted=result["shifted_approvals"])
        proposals.append(view)
        ids.update(sections)
    labels=evidence()[0]
    links=sorted([dict(ccn=k,course=labels[k]["course"],section=labels[k]["section"],affected=len(audit.affected[k]))
                  for k in original],key=lambda o:(o["course"],o["section"],o["ccn"]))
    # Include all sister sections even when nobody was able to move.
    ids.update(k for k in original if labels[k]["parent"]==labels[ccn]["parent"])
    return dict(school_id=DESIGN["school_id"],term=DESIGN["term"],tag=tag,ccn=ccn,target=p,
        evidence_type="public_simulation",real_full=None,versions=versions,
        N=audit.case["N"],K=audit.score["K"],affected=report["affected"],required=score["needed"],
        free_bound=report["base"],physical_bound=report["expanded"],target_cost=score["minimum_added"],
        target_possible=score["attainable"],max_approvals={k:cap[k]-free[k] for k in free},
        classroom=classrooms(audit,ids),choices=links,strategies=proposals,case=audit.case,
        teacher_labels=audit.score["teaching"]["tags"],missing_labels=audit.score["teaching"]["gaps"]["missing_credit_label"],
        contexts=[{**example,"K":state["score"]["K"]} for example,state in cases.values()])
