"""Read-only index for the two registered room search arms."""
from collections import Counter
from .registration import inputs,SCHOOL,DESIGN,cases
from .instance import tag
from .reassign import ARCHIVE,CONFIG
from .results import load
from ..campus.protocol import at_least,digest
import json


def recall(groups,c,plan):
    if not plan:
        return None
    people=sorted((f"W{g['fig'].zfill(2)}-{i+1:02d}",g) for g in groups for i in range(c["each"]))
    out={}
    offset=0
    for n,allocation in plan["runs"]:
        if type(n) is not int or n<=0:
            raise ValueError("Invalid assignment run")
        for uid,g in people[offset:offset+n]:
            if not allocation:
                continue
            requested=[r for r in g["slots"] if r["required"] or c["optional"]=="all"]
            if len(requested)!=len(allocation):
                raise ValueError("Incomplete FIG "+uid)
            sections=[]
            for j,r in enumerate(requested,1):
                assigned,=allocation[f"R{j}"]
                if assigned["course"]!=r["course"] or not assigned["sections"]:
                    raise ValueError("Wrong course")
                sections.extend(assigned["sections"])
            if not set(sections)<=plan["open"].keys():
                raise ValueError("Student in a closed section")
            out[uid]=dict(fig=tag(g["fig"]),sections=sections)
        offset+=n
    if offset!=len(people):
        raise ValueError("Ledger does not account for the entire group")
    return out


def records(path=ARCHIVE):
    groups=inputs()[0]
    reference={c["id"]:r for c,m,_,_,r in load() if m=="published"}
    lines=iter(path.read_text("utf8").splitlines())
    for c in cases():
        original=reference[c["id"]]["plan"]
        before=recall(groups,c,original)
        for arm in CONFIG["arms"]:
            r=json.loads(next(lines,"null"))
            expected="fig-"+c["id"]+"-"+arm
            if (not r or r["name"]!=expected or r["version"]!=CONFIG["version"]
                    or r["arm"]!=arm or r["parent_plan_hash"]!=original["sha256"]
                    or r["config_hash"]!=digest(CONFIG) or digest(sorted(before))!=r["protected_hash"]):
                raise ValueError("Mismatched or incomplete campaign")
            s,v=r["summary"],r["evidence"]
            if s["N"]!=len(groups)*c["each"] or s["pass_95"] is not None:
                raise ValueError("Incorrect scope")
            if r["plan"] and s["hard_violations"]==0:
                current=recall(groups,c,r["plan"])
                changed={k for k,o in original["open"].items() if r["plan"]["open"][k]!=o}
                assigned=Counter(row["fig"] for row in current.values())
                old=Counter(row["fig"] for row in before.values())
                if (not before.keys()<=current.keys() or len(current)!=s["K"] or s["K"]!=v["K"]
                        or len(before)!=v["previous"] or sorted(current.keys()-before.keys())!=v["gains"]
                        or changed!={m["section"] for m in v["moved"]}
                        or sorted(u for u,t in before.items() if changed.intersection(t["sections"]))
                            !=v["affected_existing"] or s["N"]!=v["N"]
                        or sum(q["upper"] for q in v["groups"])!=v["upper"]
                        or len(v["groups"])!=len(groups)
                        or {q["fig"] for q in v["groups"]}!={tag(g["fig"]) for g in groups}
                        or any(q["K"]!=assigned[q["fig"]] or q["N"]!=c["each"] or q["K"]>q["upper"]
                               or q["before"]!=old[q["fig"]] for q in v["groups"])):
                    raise ValueError("Inconsistent student or room change ledger")
            yield c,arm,r
    if next(lines,None) is not None:
        raise ValueError("Unexpected extra trial")


def progress_rows():
    for c,arm,r in records():
        s,v,raw=r["summary"],r["evidence"],r["solver"]
        has="K" in v
        yield dict(school_id=SCHOOL,term=DESIGN["term"],scenario_id=r["name"],run_id=CONFIG["version"],
            evidence_type=DESIGN["evidence_type"],coverage=dict(origin=c["id"],arm=arm,
            previous=v.get("previous"),additional_complete=len(v["gains"]) if has else None,
            changed_sections=len(v["moved"]) if has else None,incumbents_touched=len(v["affected_existing"]) if has else None,
            groups_below_95=sum(not at_least(q["K"],q["N"]) for q in v["groups"]) if has else None,
            conditional_upper=v["upper"],summary_sha256=digest(v),manifest_hash=r["manifest_hash"],
            solver_status=raw["status"],audit_s=r["audit_s"],both_improved=v.get("both_improved"),
            simulated_threshold=s.get("threshold_met")),**{k:s[k] for k in ("N","K","hard_violations","pass_95","status")},
            instructor_load_p95=v.get("instructor_load_p95"),student_load_p95=v.get("student_load_p95"),
            runtime_s=raw["runtime_s"],blocker="incomplete_public_data_conditional_enrollments",
            artifact_path="university/madison/redistribution.jsonl")


DAYS=json.loads(ARCHIVE.with_name("redistribute_days.json").read_text("utf8"))


def weights(case):
    yield DAYS["default_weights"]
    if case["id"]==DAYS["sensitivity"]:
        yield from DAYS["extra_weights"]


def scheduled_days():
    items=list(records())
    if digest([row for _,_,row in items])!=DAYS["parent_sha256"]:
        raise ValueError("Prior room search changed")
    for case,arm,row in items:
        for ws,wt in weights(case):
            yield dict(school_id=SCHOOL,term=DESIGN["term"],scenario_id=row["name"],
                run_id=f"{DAYS['version']}-{ws}{wt}-registered",evidence_type=DESIGN["evidence_type"],
                coverage=dict(source_hash=digest(row),config_hash=digest(DAYS),origin=case["id"],
                              arm=arm,weights=[ws,wt],frozen_complete=row["summary"]["K"]),
                N=row["summary"]["N"],status="registered",blocker="conditional_classroom_and_staff_only",
                artifact_path="university/madison/redistribute_days.json")
