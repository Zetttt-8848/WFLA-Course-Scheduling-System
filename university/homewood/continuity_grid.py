"""Preserve all v2 arms and keep institutional enrollment metrics out of room-only trials."""
from ..campus.protocol import digest
from ..campus.runner import read
from .observation import BASE,STUDY
from .review import panels


def progress_rows():
    design=read(BASE/"continuity.json")
    for arm,_ in panels():
        yield dict(school_id=STUDY["school_id"],term=STUDY["term"],scenario_id=arm["scenario_id"],
                   run_id=design["version"]+"-registered",evidence_type=STUDY["evidence_type"],
                   status="registered",blocker="periods_only_no_student_claims",
                   coverage=dict(**arm,protocol=digest(design)),artifact_path="university/homewood/continuity.json")
