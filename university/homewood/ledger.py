"""Public room witnesses never supply a student denominator."""
from ..campus.runner import read
from ..campus.protocol import digest
from .observation import STUDY
from .experiment import ARCHIVE,validate


def progress_rows():
    archive=read(ARCHIVE)
    data=validate(archive)
    for entry in data["results"]:
        a,s=entry["arm"],entry["summary"]
        k=a["scenario_id"]
        yield dict(school_id=STUDY["school_id"],term=STUDY["term"],scenario_id=k,
              run_id=STUDY["version"],evidence_type=STUDY["evidence_type"],status="reference_only",
              runtime_s=archive["run"]["per_scenario_s"][k],artifact_path="university/homewood/pressure.json",
              blocker="first_screen_superseded_by_cs_review_no_observed_demand_or_room_permission",
              coverage=dict(source_keys=data["inventory"]["search_keys"],included_keys=data["inventory"]["retained_keys"],
                            scope=a["pool"],identity=a["identity"],closed=a["closed"],rooms=a["rooms"],
                            max_concurrent=data["overview"][a["identity"]]["max_concurrent"],peak_missing=s["peak_missing"],
                            missing_room_minutes=s["missing_room_minutes"],extra_room_minutes=s["extra_missing_room_minutes"],
                            time_specific_only=True,physical_witness_hash=digest(s),archive_hash=archive["report_hash"]))
