"""Necessary conditions receive no additional K. Only verified hypothetical schedules carry K."""
from . import duty_envelope_study as study
from .oracle import require
from .study import read


def rows():
    packet = read(study.ARCHIVE)
    study.validate(packet)
    for item in packet["results"]:
        data = item["result"]
        for index, cell in enumerate(data["cells"]):
            witness, k = None, None
            if cell["status"] == "witness":
                witness = data["witnesses"][cell["witness"]]
                require(witness["verified"] and not witness["detail"]["violations"] and
                        not witness["intact_lost"] and data["within_memory"], "Unverified workload transfer")
                k = witness["detail"]["K"]
            metadata = dict(counterfactual=True, authorized=False, extra_teacher_qualifications=False,
                            original_K=data["original_K"], original_recovered=data["original_recovered"],
                            original_receipt=data["receipt"], condition=cell, failure=data["failure"],
                            peak_mib=item["peak_mib"], collective_timing=item["timing"],
                            recovered_offline=witness["detail"]["recovered"] if witness else None)
            yield dict(school_id="dated-enrollment.example", term="2026-fall",
                       scenario_id=f"hypothetical_workload_{data['N']}_2",
                       run_id=f"{packet['registration']['id']}.{index:02d}", evidence_type="synthetic",
                       N=data["N"], K=k, hard_violations=0 if witness else None, pass_95=None,
                       affected=300, recovered=None, newly_unserved=0 if witness else None,
                       runtime_s=None, coverage=metadata, status=cell["status"],
                       blocker="hypothetical_workload_only",
                       artifact_path="university/coordination/duty-envelope-results.json")


progress_rows = rows
