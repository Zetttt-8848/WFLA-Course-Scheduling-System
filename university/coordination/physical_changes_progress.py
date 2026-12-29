"""Every scheduled comparison is retained. Missing witnesses have no comparison."""
from . import physical_changes as changes, physical_changes_study as study
from .study import read


def rows():
    packet = read(study.ARCHIVE)
    study.validate(packet)
    for item in packet["results"]:
        result = item["result"]
        for pair in result["rows"]:
            left, right, delta = (pair[k] for k in ("left", "right", "changes"))
            receipt = {name: result["evidence"][name] for name in (left, right)}
            data = dict(diagnostic_only=True, left=left, right=right, controls=receipt,
                        changes=delta, collective_timing=item["timing"], peak_mib=item["peak_mib"])
            yield dict(school_id="dated-enrollment.example", term="2026-fall",
                       scenario_id=f"multi-{result['N']}-0", run_id=f"{changes.ID}.{left}.{right}",
                       evidence_type="synthetic", N=result["N"], K=None, hard_violations=None, pass_95=None,
                       affected=None, recovered=None, newly_unserved=None, runtime_s=None, coverage=data,
                       status="diagnostic" if delta is not None else "missing_witness",
                       blocker="synthetic_comparison_only",
                       artifact_path="university/coordination/physical-changes-results.json")


progress_rows = rows
