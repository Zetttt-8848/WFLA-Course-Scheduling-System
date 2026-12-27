"""Separate prospective workload budgets from the observed service and from one another."""
from . import duty_expansion_study as study
from .oracle import require
from .study import read


def rows():
    packet = read(study.ARCHIVE)
    study.validate(packet)
    data = packet["result"]
    grid = data["grid"]
    by_id = {x["id"]: x for x in grid["cases"]}
    for index, cell in enumerate(grid["cells"]):
        winner = cell["best"]
        verified = winner is not None
        if verified:
            record = by_id[winner]
            require(record["valid"] and record["violations"] == 0 and cell["K"] == record["K"]
                    and str(winner) in data["witnesses"], "Unverified prospective allocation")
        coverage = dict(counterfactual=True, authorized=False, controls=data["control"],
                        condition=cell, extra_teacher_qualifications=False,
                        search_batch_timing=packet["timing"], peak_mib=packet["peak_mib"])
        yield dict(school_id="dated-enrollment.example", term="2026-fall",
                   scenario_id="hypothetical_workload_800_2", run_id=f"{packet['registration']['id']}.{index:02d}",
                   evidence_type="synthetic", N=grid["N"], K=cell["K"] if verified else None,
                   hard_violations=0 if verified else None, affected=grid["affected"],
                   recovered=None, newly_unserved=0 if verified else None,
                   pass_95=None, runtime_s=None, coverage=coverage, status=cell["status"],
                   blocker="hypothetical_workload_only",
                   artifact_path="university/coordination/duty-expansion-results.json")


progress_rows = rows
