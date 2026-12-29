"""One conditional analysis per original synthetic school, without another earned count."""
from . import calendar_diagnosis_study as study
from .study import read


def rows():
    packet = read(study.ARCHIVE)
    study.validate(packet)
    for item in packet["results"]:
        s = item["result"]
        yield dict(school_id=item["school"], term="2026-fall", scenario_id="normal",
                   run_id=packet["registration"]["id"], evidence_type="synthetic",
                   N=s["N"], K=None, hard_violations=None, pass_95=None,
                   coverage=dict(proof_only=True, source=item["prior"], observations=s),
                   status="conditional_upper_bound" if s["limits"]["raw_upper"] is not None else "unresolved",
                   blocker="synthetic_diagnostic", runtime_s=None,
                   artifact_path="university/coordination/calendar-diagnosis-results.json")


progress_rows = rows
