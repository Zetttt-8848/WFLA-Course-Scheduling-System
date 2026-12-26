"""Test the necessary room profile on every protected v3 closure, retaining failures and v7 costs."""
from __future__ import annotations

import argparse
from pathlib import Path
from time import monotonic

from ..campus.protocol import digest
from ..campus.runner import environment, peak_mib, read, save
from .band_trial import context, check_parent
from .observation import BASE
from .reserve_check import independent
from .fleet_bounds import DESIGN, ARCHIVE as BOUNDS, PRIOR, prepare, validate as floors
from .fleet_check import confirmed, fits, envelope

ARCHIVE=BASE/"fleet_results.json"


def identity():
    inputs = read(BOUNDS)
    required = floors(inputs)
    files = ("fleet_search.py","fleet_trial.py","fleet_check.py","color_repair.py",
             "restore.py","reserve_plan.py","verify_restore.py","reserve_check.py","fixed_rooms.py")
    return dict(code=digest({k:(BASE/k).read_text("utf8") for k in files}),
                bounds=inputs["hash"],proposal=required,design=digest(DESIGN))


def sizes(row):
    return [int(c) for c in row["capacities"].split(" / ") if c]


def v7_assignment(reserve, color, row):
    name = row["scenario_id"]+".json"
    if row["searched"]:
        prior = read(color/name)["plan"]["plan"]
    else:
        prior = read(reserve/name)["plans"][str(row["target"])]["plan"]
    if digest(prior)!=row["assignment_hash"]:
        raise ValueError("Incorrect v7 witness")
    return prior


def starting(source, baseline):
    table = {r["arm"]["scenario_id"]:r for r in read(PRIOR)["payload"]["rows"]}
    normal = {}
    for graph, groups, actual, arm, rooms in context(source, table):
        key = arm["demand"],arm["identity"],arm["capacity"]
        tag = arm["scenario_id"]
        if not arm["closed"]:
            normal[key] = check_parent(baseline,table[tag])["plans"]["global"]
            continue
        yield graph, groups, actual, arm, rooms, normal[key]


def test(graph, actual, rooms, original, record, proposal, folder, old_plan, signature, fresh, cache):
    tag, goal = record["scenario_id"],str(record["target"])
    path = folder/(tag+"-"+goal+".json")
    code = digest([signature,original,rooms,record,proposal])
    previous = sizes(record)
    reuse = fits(previous,proposal)
    if fresh:
        from .fleet_search import attempt
        start = monotonic()
        if reuse:
            plan, logs = old_plan, [dict(reuse="v7")]
        else:
            allow = record["affected"]-record["required"]
            plan, logs = attempt(graph,rooms,original,allow,proposal)
        solve_s = monotonic()-start
        fallback = plan is None
        if fallback:
            plan = old_plan
    else:
        archived = read(path)
        row, plan = archived["record"],archived["plan"]
        fallback, logs = row["fallback"],row["log"]
        if (digest(row)!=archived["hash"] or row["identity"]!=code or not logs or
                row["reuse"]!=reuse or row["goal"]!=goal or row["scenario_id"]!=tag):
            raise ValueError("Changed trial code, inputs or results")
    if (fallback or reuse) and plan!=old_plan:
        raise ValueError("Prior placement changed")
    start = monotonic()
    result = confirmed(actual,rooms,original,record,previous if fallback else proposal,
                       plan,prepared=cache)
    check_s = monotonic()-start
    if fresh:
        row = dict(scenario_id=tag,goal=goal,identity=code,reuse=reuse,fallback=fallback,
                   solve_s=solve_s,check_s=check_s,log=logs,score=result,peak_mib=peak_mib())
        save(path,dict(record=row,plan=plan,hash=digest(row)))
    elif row["score"]!=result:
        raise ValueError("Changed v8 placement")
    return row


def validate(archive):
    data = archive["payload"]
    spec = identity()
    if archive["hash"]!=digest(data) or data["signature"]!=spec:
        raise ValueError("Invalid combination archive")
    old = prepare()
    values = {g:[] for g in spec["proposal"]}
    for row in data["rows"]:
        goal = row["goal"]
        before = old[row["scenario_id"]].pop(goal)
        limits = spec["proposal"][goal]
        result = row["score"]
        if (not row["log"] or row["reuse"]!=fits(sizes(before),limits)
            or (row["reuse"] and row["fallback"])
            or not before["required"]<=result["recovered"]<=before["affected"]
            or result["missing"]!=before["previous_missing"]+before["affected"]-result["recovered"]
            or not before["lower"]<=len(result["sizes"])<=len(limits)
            or sorted(result["sizes"],reverse=True)!=result["sizes"]
            or (not row["fallback"] and not fits(result["sizes"],limits))
            or ((row["fallback"] or row["reuse"]) and (sizes(before)!=result["sizes"]
                or result["assignment_hash"]!=before["assignment_hash"]))):
            raise ValueError("Invalid v8 common-fleet trial")
        values[goal].append(result)
    if any(old.values()):
        raise ValueError("Missing trials")
    output = {}
    for goal,results in values.items():
        required = spec["proposal"][goal]
        proven = envelope(results,len(required))
        if not fits(required,proven):
            raise ValueError("Constructed fleet contradicts capacity bounds")
        output[goal] = dict(lower=required,upper=proven,necessary=sum(required),seats=sum(proven),
                           exact=required==proven,reused=sum(r["reuse"] for r in data["rows"] if r["goal"]==goal),
                           unresolved=sum(r["fallback"] for r in data["rows"] if r["goal"]==goal))
    return output


def process(action,source,baseline,reserve,color,folder,archive):
    signature = identity()
    head = folder/"registration.json"
    if action=="run" and not head.exists():
        save(head,dict(signature=signature,environment=environment()))
    recorded = read(head)
    if recorded["signature"]!=signature:
        raise ValueError("Cannot mix different v8 trials")
    old = prepare()
    rows = []
    for graph, _, actual, arm, rooms, original in starting(source,baseline):
        tag = arm["scenario_id"]
        cache = independent(actual,rooms,original)
        for goal,proposal in signature["proposal"].items():
            ref = old[tag][goal]
            prior = v7_assignment(reserve,color,ref)
            fresh = action=="run" and not (folder/(tag+"-"+goal+".json")).exists()
            result = test(graph,actual,rooms,original,ref,proposal,folder,prior,signature,fresh,cache)
            rows.append(result)
            if not result["reuse"] or len(rows)%20==0:
                kind = "fallback" if result["fallback"] else ("v7" if result["reuse"] else "changed")
                print(len(rows),goal,tag,kind,sum(result["score"]["sizes"]),round(result["solve_s"],3),flush=True)
    payload = dict(**recorded,rows=rows)
    updated = dict(payload=payload,hash=digest(payload))
    summary=validate(updated)
    if action=="collect":
        save(archive,updated)
    elif action=="verify" and updated!=read(archive):
        raise ValueError("Expected another archive")
    print(action,updated["hash"],summary,flush=True)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("run","collect","verify"))
    for key in ("source","baseline","reserve","color","folder"):
        cli.add_argument("--"+key,required=True,type=Path)
    cli.add_argument("--archive",type=Path,default=ARCHIVE)
    a=cli.parse_args()
    process(a.action,a.source,a.baseline,a.reserve,a.color,a.folder,a.archive)
