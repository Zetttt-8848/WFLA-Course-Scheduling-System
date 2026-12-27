"""Proof-only records applicable to a family of full initial timetables."""
from . import advance, advance_study as study
from .study import read


def rows():
    packet = read(study.ARCHIVE)
    study.validate(packet)
    for key, row in packet["results"].items():
        n, pairs = map(int, key.split("-"))
        outcome = row["result"]
        data = dict(proof_only=True, timing=row["timing"], peak_mib=row["peak_mib"], failure=row["failure"])
        if outcome:
            data.update(original=outcome["previous_control"], potential_exposure=outcome["coverage"]["U"],
                        all_initial_plans=outcome["conditions"], original_ceiling=outcome["fixed_exposure_upper"])
        yield dict(school_id="dated-enrollment.example", term="2026-fall",
                   scenario_id=f"advance_{n}_{pairs}", run_id=advance.ID, evidence_type="synthetic",
                   N=n, K=None, hard_violations=None, pass_95=None, affected=None, recovered=None,
                   newly_unserved=None, coverage=data, runtime_s=(row["timing"] or {}).get("proof_s"),
                   status="conditional_upper_bound" if outcome else "unresolved",
                   blocker="synthetic_bound_only", artifact_path="university/coordination/advance-results.json")


progress_rows = rows
