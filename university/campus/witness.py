"""Compact, lossless, deterministic timetable certificates for public experiments."""
from __future__ import annotations
from itertools import groupby
from .protocol import digest
from .schema import Invalid
from .runner import signpost


def pack(plan,m):
    """Use sorted, frozen IDs and runs of identical assignments. No IDs are dropped."""
    if plan is None:
        return None
    if plan.get("input_hash")!=m["input_hash"] or sorted(plan["assignments"])!=m["member_ids"]:
        raise Invalid("Timetable and manifest disagree")
    ledger=plan["assignments"]
    ranges=[]
    pool=[]
    indexes={}
    for selection,items in groupby(ledger[k] for k in m["member_ids"]):
        key=digest(selection)
        if key not in indexes:
            indexes[key]=len(pool)
            pool.append(selection)
        ranges.append([sum(1 for _ in items),indexes[key]])
    return dict(open=plan["open"],runs=ranges,packages=pool,plan_hash=digest(plan))


def unpack(data,m):
    if data is None:
        return None
    ids=m["member_ids"]
    table={}
    i=0
    for count,idx in data["runs"]:
        if (type(count) is not int or count<1 or i+count>len(ids)
                or type(idx) is not int or not 0<=idx<len(data["packages"])):
            raise Invalid("Bad run in compressed ledger")
        for u in ids[i:i+count]:
            table[u]=data["packages"][idx]
        i+=count
    plan=dict(open=data["open"],assignments=table,input_hash=m["input_hash"])
    if i!=len(ids) or digest(plan)!=data["plan_hash"]:
        raise Invalid("Damaged public certificate")
    return plan


def compact(bundle):
    m=bundle["manifest"]
    if m["evidence_type"] not in ("synthetic","public_simulation"):
        raise Invalid("Only synthetic requests can enter this experimental journal")
    raw=bundle["solver"]
    a=bundle["audit"]
    log={k:v for k,v in raw.items() if k not in ("plan","excluded_options")}
    log["excluded_digest"]=digest(raw.get("excluded_options",{}))
    return dict(manifest_hash=digest(m),roster_hash=m["demand_hash"],input_hash=m["input_hash"],
                variant=m["variant"],started_utc=bundle["started_utc"],audit_s=bundle["audit_s"],
                log=log,table=pack(raw["plan"],m),outcomes_hash=digest(a.get("outcomes") if a else None),
                summary=bundle["summary"])


def replay(doc,m,record,*,affected=()):
    if m["evidence_type"] not in ("synthetic","public_simulation") or digest(m)!=record["manifest_hash"]:
        raise Invalid("Unrecognized registration")
    if (m["demand_hash"]!=record["roster_hash"] or m["input_hash"]!=record["input_hash"]
            or record["variant"]!=m["variant"] or m["seed"]!=record["log"]["seed"]):
        raise Invalid("Input, seed or cohort mismatch")
    plan=unpack(record["table"],m)
    audit,totals=signpost(doc,m,{**record["log"],"plan":plan},affected=affected)
    if digest(audit.get("outcomes") if audit else None)!=record["outcomes_hash"] or totals!=record["summary"]:
        raise Invalid("Recorded metrics disagree with the audited timetable")
    return plan,audit


def line(doc,record,run_id,artifact_path,*,loads=None,changes=None,extra=None):
    """One result, one ledger row. A diagnostic score never becomes a real-school claim."""
    result=record["summary"]
    raw=record["log"]
    cover={k:result.get(k) for k in ("threshold_met","required_rate","primary_rate","alternative_rate",
                          "open_count","candidate_sections","teachers_used","groups_below","worst")}
    cover.update(solver=raw["status"],peak_mib=raw["peak_mib"],candidate_s=raw["candidate_s"],
                 input_hash=record["input_hash"],**(extra or {}))
    row=dict(school_id=doc["school_id"],term=doc["term"],scenario_id=doc["scenario_id"],run_id=run_id,
             evidence_type=doc["evidence_type"],coverage=cover,
             N=result["N"],K=result["K"],hard_violations=result["hard_violations"],pass_95=None,
             runtime_s=raw["runtime_s"],status=result["status"],artifact_path=artifact_path,
             blocker="development_only" if result["threshold_met"] else result["status"])
    if loads is not None:
        row.update(student_load_p95=loads["student"]["all"]["peak"]["p95"],
                   instructor_load_p95=loads["instructor"]["all"]["peak"]["p95"])
    if changes:
        row.update({k:changes[k] for k in ("affected","recovered","newly_unserved")})
        cover.update(recovery_ok=changes["recovery_ok"],changed_sections=changes["changed_sections"])
    return row
