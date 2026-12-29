"""Separate proof-only records from all new, hypothetical, single-trial allocations."""
from . import conditional_groups_study as study
from .study import read


def rows():
    packet = read(study.ARCHIVE)
    study.validate(packet)
    run = packet["registration"]["id"]
    for item in packet["results"]:
        summary = item["result"]
        data = study.details(item)
        base = dict(school_id=item["school"], term="2026-fall", scenario_id="normal",
                    evidence_type="synthetic", N=summary["N"], pass_95=None,
                    artifact_path="university/coordination/conditional-groups-results.json")
        src = data["scan"]["source"]
        yield dict(**base, run_id=run, K=None, hard_violations=None, status="conditional_upper_bound",
                   coverage=dict(proof_only=True, source=src, observations=summary, offline=item["timing"]),
                   runtime_s=None, blocker="synthetic_diagnostic")
        for attempt in data["attempts"]:
            job = attempt["stamp"]["identity"]["objective"]
            receipt = attempt["report"]
            row = data["report"]["candidates"][job["key"]]
            recorded = row["effects"] if row["earned"] else None
            peak = {role: recorded["workload"][role]["peak_after"]["p95"] if recorded else None
                    for role in ("student", "instructor")}
            yield dict(**base, run_id=run+"-"+job["key"], K=recorded["counts"][0] if recorded else None,
                       hard_violations=row["hard_violations"] if recorded else None,
                       status="verified_hypothetical" if recorded else "unresolved",
                       coverage=dict(proof_only=False, source=src, objective=job, receipt=receipt,
                                     reason=row["reason"], unrestricted_release=False,
                                     totals=recorded["totals"] if recorded else None,
                                     groups=recorded["counts"] if recorded else None,
                                     rights=recorded["people"] if recorded else None),
                       student_load_p95=peak["student"], instructor_load_p95=peak["instructor"],
                       runtime_s=receipt["runtime_s"], blocker="synthetic_prepublication_only")


progress_rows = rows
