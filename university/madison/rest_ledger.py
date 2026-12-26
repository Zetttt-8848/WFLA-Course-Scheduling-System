"""Connect each rest comparison to its frozen, earlier single-student allocations."""
import json

from ..campus.protocol import at_least,digest
from .rest_trials import references,DATA,CONFIG,identify
from .registration import SCHOOL,DESIGN
from .ledger import records


def archived_v2(path=DATA):
    original={(case["id"],arm):r for case,arm,r in records()}
    source=iter(path.read_text("utf8").splitlines())
    for parent in references().values():
        ref=original[parent["case"],parent["arm"]]
        for group in CONFIG["groups"]:
            row=json.loads(next(source,"null"))
            if (not row or row["name"]!=identify(parent,group) or row["version"]!=CONFIG["version"]
                    or row["config_hash"]!=digest(CONFIG) or row["solver"]["mode"]!=group["mode"]
                    or row["source_hash"]!=digest(ref) or row["weights"]!=parent["weights"]
                    or row["case"]!=parent["case"] or row["arm"]!=parent["arm"]):
                raise ValueError("Incorrect rest experiment identity")
            v=row["evidence"]
            s=row["summary"]
            if s["N"]!=ref["summary"]["N"] or s["pass_95"] is not None:
                raise ValueError("Inconsistent roster, scope or status")
            if v:
                actual={m["id"] for m in v["moves"]}
                if (v["prior_time_hash"]!=digest(parent) or v["time_group"]!=group["id"]
                        or v["allocation_hash"]!=parent["evidence"]["allocation_hash"]
                        or s["hard_violations"] or not v["prior_guard"]
                        or s["K"]!=ref["summary"]["K"] or v["student"]["common"]!=s["K"]
                        or actual!=set(row["edits"]) or len(actual)!=len(v["moves"])
                        or not actual<=ref["plan"]["open"].keys()
                        or any(row["edits"][i]==ref["plan"]["open"][i] for i in actual)
                        or v["lecture_changes"]!=sum(m["from_time"]["days"]=="TR" for m in v["moves"])
                        or not group["lecture"] and v["lecture_changes"]
                        or group["mode"]=="rest" and v["secondary_increases"]):
                    raise ValueError("Rest guarantees, assignments or movements changed")
                for role in ("student","instructor"):
                    for pop,field in (("all","after_all"),("active","active_after")):
                        floor=v["limits"][role][pop]
                        r=v[role][field]
                        if (r["n"]!=floor["n"] or r["p95"]<floor["p95_floor"]
                            or len(floor["examples"])!=floor["n"]//20+1 or floor["at_or_above"]<len(floor["examples"])):
                            raise ValueError("Invalid percentile lower bound")
            elif s["K"] is not None and s["hard_violations"]==0:
                raise ValueError("Missing retained population")
            below=sum(not at_least(item["K"],item["N"]) for item in ref["evidence"]["groups"])
            yield row,group,below
    if next(source,None) is not None:
        raise ValueError("Unexpected extra rest experiment")


def progress_rows():
    for trial,arm,below in archived_v2():
        s,raw,e=trial["summary"],trial["solver"],trial["evidence"] or {}
        stats=dict(origin=trial["case"],room_choice=trial["arm"],weights=trial["weights"],condition=arm,
                   schedule_hash=trial["plan_hash"],source_hash=trial["source_hash"],config_hash=trial["config_hash"],
                   summary_hash=digest(e),simulated_threshold=s.get("threshold_met"),runtime_status=raw["status"],
                   prior_guard=e.get("prior_guard"),prior_improved=e.get("prior_improved"),
                   initial_guard=e.get("initial_guard"),initial_improved=e.get("initial_improved"),
                   audit_s=trial["audit_s"],lecture_changes=e.get("lecture_changes"),figs_below=below if e else None)
        if e:
            stats.update(moved=len(e["moves"]),secondary_losses=len(e["secondary_increases"]),
                         allocation_hash=e["allocation_hash"])
            for role in ("student","instructor"):
                data=e[role]
                stats[role]=dict(active=data["common"],active_before=data["active_before"]["p95"],
                        active_after=data["active_after"]["p95"],prior_all=data["prior_all"]["p95"],
                        all_lower=e["limits"][role]["all"]["p95_floor"],peak_improved=data["paired"]["peak"]["improved"],
                        peak_worse=data["paired"]["peak"]["worse"],long_gaps_worse=data["paired"]["long_gaps"]["worse"],
                        travel_worse=data["paired"]["travel_minutes"]["worse"])
        yield dict(school_id=SCHOOL,term=DESIGN["term"],scenario_id=trial["name"],run_id=CONFIG["version"],
                    evidence_type=DESIGN["evidence_type"],coverage=stats,
                    **{k:s[k] for k in ("N","K","hard_violations","pass_95","status")},
                    student_load_p95=e["student"]["after_all"]["p95"] if e else None,
                    instructor_load_p95=e["instructor"]["after_all"]["p95"] if e else None,
                    runtime_s=raw["runtime_s"],blocker="conditional_menu_no_real_roster_or_teaching_authorization",
                    artifact_path="university/madison/rest.jsonl")
