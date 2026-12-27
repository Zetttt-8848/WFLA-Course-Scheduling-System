"""Read-only, audited ECON incident replay. Never reads or replaces the active local workspace."""
from __future__ import annotations

from functools import lru_cache

from ..campus.protocol import digest
from ..campus.runner import read
from ..policies.berkeley_staff import credits
from ..berkeley import headroom_run as room, cancel_run as cancel, burden_run as burden
from ..berkeley import guard_run as guard, days_run as attendance
from ..berkeley.days_policy import order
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
    protections={}
    for kind,source,signature in (("personal",guard,guard.identity(paid,personal)),
                                  ("days",attendance,attendance.identity())):
        archive=read(source.ARCHIVE)
        payload=archive["payload"]
        if (digest(payload)!=archive["hash"] or payload["header"]["inputs"]!=signature
                or list(source.CFG["targets"])!=list(room.CFG["targets"])
                or kind=="personal" and archive["hash"]!=attendance.CFG["prior"]):
            raise ValueError("Invalid personal protection archive")
        versions[kind]=archive["hash"]
        if len(payload["panels"])!=len(modes):
            raise ValueError("Missing protection panel")
        panels={}
        for panel in payload["panels"]:
            tag=panel["tag"]
            if (tag not in modes or tag in panels or panel["parent"]!=digest(modes[tag])
                    or [r[0] for r in panel["runs"]]!=setup["inputs"]["ccns"]
                    or any(len(r[1])!=len(source.MODES)*len(room.CFG["targets"]) for r in panel["runs"])):
                raise ValueError("Ungrounded personal protection")
            panels[tag]=dict(panel["runs"])
        protections[kind]=panels
    return scenarios,setup,manifest,modes,guarded,versions,protections


@lru_cache(maxsize=3)
def context(tag):
    cases,head,manifest,modes,guarded,_,_=catalog()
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
    simple="peak" in score.get("paired",{})
    result=dict(mode=mode,K=score["K"],recovered=score["recovered"],changes=rows,
           additions=awards,extra=sum(awards.values()),elapsed=time,newly_served=score.get("new_complete",0),
           moved=score.get("unrelated_moved",0),lost=score.get("new_losses",0),
           peak_worse=(score["paired"]["peak"][1] if simple else score["peak_worse"]),
           adjacent_worse=(score["paired"]["adjacent"][1] if simple else score["adjacent_worse"]),
           workload_p95=score["student_p95"],teaching_p95=score["instructor_p95"],
           below=score["below"],worst=score["worst"],worst_N=score["worst_N"],worst_K=score["worst_K"],
           assignment_hash=score["assignment_hash"],hard_violations=score["hard_violations"])
    return result,ids


def protections_for(audit,tag,ccn,target,selected,network,archive):
    """Rebuild the exact entries and verify residual costs before showing a policy."""
    index=room.CFG["targets"].index(target)
    policies={}
    witnesses=[]
    for key,source in (("personal",guard),("days",attendance)):
        for slot,policy in enumerate(source.MODES):
            row=archive[key][tag][ccn][index*len(source.MODES)+slot]
            final=burden.patch(selected,row[0])
            axes=source.CFG["modes"][policy]
            margin=(source.CFG["day_increase"][policy] if source is attendance else
                    0 if "days" in axes else None)
            if source is guard:
                result=guard.review(audit,ccn,selected,final,network,axes)
                vector=guard.changes(result)
            else:
                result=attendance.examine(audit,ccn,selected,final,network,axes,margin)
                vector=attendance.summary(result)
            if digest(result)!=row[2] or digest(vector)!=digest(row[1]):
                raise ValueError("Protected plan does not match personal or seat certificates")
            policies[policy]=result["cost"]
            patch=changes(audit,ccn,network[0],final)
            view,sections=outcome(audit,ccn,policy,patch,result,row[-1])
            days=result["paired"]["approval"]["days"]
            view.update(primary_before=result["before"][0],primary_after=result["cost"][0],
                        shifted=result["shifted_approvals"],guarded=axes,day_limit=margin,
                        more_days=sum(n for d,n in days if d>0),fewer_days=sum(n for d,n in days if d<0),
                        max_day_increase=max((d for d,_ in days),default=None),
                        day_sum=sum(d*n for d,n in days))
            witnesses.append((view,sections))
    order(policies["two"],policies["nine"],policies)
    return witnesses


@lru_cache(maxsize=8)
def project(tag,ccn,p):
    cases,_,_,_,_,versions,protections=catalog()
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
    for view,sections in protections_for(audit,tag,ccn,p,selected,(places,free,cap),protections):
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
