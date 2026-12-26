"""Read frozen time-only choices and confirm the complete allocation against the earlier runs."""
from __future__ import annotations
import json

from ..campus.protocol import digest
from .registration import SCHOOL,DESIGN,inputs
from .day_trials import DATA,DAYS,code,records,weights,ROLES
from .ledger import recall


def archived(path=DATA):
    groups=inputs()[0]
    parents=list(records())
    if digest([row for _,_,row in parents])!=DAYS["parent_sha256"]:
        raise ValueError("Time comparisons require the original room archive")
    rows=iter(path.read_text("utf-8").splitlines())
    for case,arm,ref in parents:
        plan=ref["plan"]
        complete=recall(groups,case,plan)
        people=sorted(f"W{g['fig'].zfill(2)}-{i+1:02d}" for g in groups for i in range(case["each"]))
        alloc=dict(zip(people,(a for n,a in plan["runs"] for _ in range(n)),strict=True))
        if set(complete)!={u for u,a in alloc.items() if a} or len(people)!=len(alloc):
            raise ValueError("Incomplete participant registry")
        for pair in weights(case):
            row=json.loads(next(rows,"null"))
            if (not row or row["name"]!=code(case,arm,*pair) or row["case"]!=case["id"]
                    or row["weights"]!=pair or row["arm"]!=arm or row["source_hash"]!=digest(ref)
                    or row["config_hash"]!=digest(DAYS) or row["version"]!=DAYS["version"]):
                raise ValueError("Missing or changed time-only trial")
            s=row["summary"]
            v=row["evidence"]
            if s["N"]!=len(people) or s["pass_95"] is not None:
                raise ValueError("Incorrect roster or evidence scope")
            if v:
                if (v["allocation_hash"]!=digest(alloc) or s["K"]!=len(complete) or s["hard_violations"]!=0
                        or v["student"]["common"]!=len(complete) or not v["prior_guard"]
                        or len(row["edits"])!=len(v["moves"])
                        or any(row["edits"][m["id"]]==plan["open"][m["id"]] for m in v["moves"])
                        or set(row["edits"])!={m["id"] for m in v["moves"]}
                        or any(v[role]["paired"][field]["worse"]!=0
                               for role in ROLES for field in ("peak","adjacent_high"))):
                    raise ValueError("Mismatch between prior and retained assignments")
            elif s["K"] is not None and s["hard_violations"]==0:
                raise ValueError("Missing comparison evidence")
            yield case,arm,pair,row
    if next(rows,None) is not None:
        raise ValueError("Additional unregistered time-only trial")


def progress_rows():
    for case,arm,pair,r in archived():
        s,raw=r["summary"],r["solver"]
        v=r["evidence"] or {}
        coverage=dict(origin=case["id"],arm=arm,weights=pair,source_hash=r["source_hash"],
                      manifest_hash=r["manifest_hash"],solver_status=raw["status"],audit_s=r["audit_s"],
                      simulated_threshold=s.get("threshold_met"),moves=len(v["moves"]) if v else None,
                      groups_below=s.get("groups_below"),summary_sha256=digest(v),
                      fixed_allocation=v.get("allocation_hash"))
        if v:
            for key in ("prior_guard","prior_improved","initial_guard","initial_improved"):
                coverage[key]=v[key]
            for who in ROLES:
                p=v[who]["paired"]
                coverage[who]=dict(common=v[who]["common"],before_p95=v[who]["prior_all"]["p95"],
                    peak_improved=p["peak"]["improved"],peak_worse=p["peak"]["worse"],
                    long_gaps_worse=p["long_gaps"]["worse"],travel_worse=p["travel_minutes"]["worse"],
                    longest_run_worse=p["longest_run"]["worse"])
        yield dict(school_id=SCHOOL,term=DESIGN["term"],scenario_id=r["name"],run_id=DAYS["version"],
            evidence_type=DESIGN["evidence_type"],coverage=coverage,
            **{k:s[k] for k in ("N","K","hard_violations","pass_95","status")},
            instructor_load_p95=v["instructor"]["after_all"]["p95"] if v else None,
            student_load_p95=v["student"]["after_all"]["p95"] if v else None,
            runtime_s=raw["runtime_s"],blocker="conditional_placement_and_partial_coverage",
            artifact_path="university/madison/days.jsonl")
