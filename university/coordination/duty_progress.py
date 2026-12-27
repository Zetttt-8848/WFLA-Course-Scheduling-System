"""Progress rows for the teaching ceilings, never new schedule scores."""
from . import duty, duty_study
from .study import read


def rows():
    packet = read(duty_study.ARCHIVE)
    duty_study.validate(packet)
    for key, item in packet["results"].items():
        r = item["result"]
        proof = r["proof"]
        limit = proof["layers"][duty.LAYER[-1]] if proof else {}
        coverage = dict(
            proof_only=True, indexed_receipt=r["receipt"], original_K=r["K"],
            original_hard_violations=r["hard_violations"], recovered_by_deadline=r["old_by_deadline"],
            recovered_offline=r["recovered"], original_local_service=r["old_local_service"],
            deadline_s=20, affected_upper=limit.get("affected_upper"),
            overall_upper=limit.get("overall_upper"), affected_target=proof["target"] if proof else None,
            min_extra_duties=proof["min_extra_duties"] if proof else None,
            layers=proof["layers"] if proof else None, attained=r["attained"], failure=r["failure"],
            timing=item["timing"], peak_mib=item["peak_mib"])
        yield dict(school_id="dated-enrollment.example", term="2026-fall",
                   scenario_id=f"online_{r['N']}_{r['exposure']}", run_id=duty.ID,
                   evidence_type="synthetic", N=r["N"], K=None, hard_violations=None,
                   affected=r["affected"], recovered=None, newly_unserved=None, pass_95=None,
                   runtime_s=item["timing"]["proof_s"], coverage=coverage,
                   status="conditional_upper_bound" if proof else "unresolved",
                   blocker="synthetic_bound_only", artifact_path="university/coordination/duty-results.json")


progress_rows = rows
