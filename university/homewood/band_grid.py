"""All registered inputs remain in both runs. This grid does not require distributing course data."""
from ..campus.protocol import digest
from ..campus.runner import read
from .observation import BASE,STUDY
from .review import panels

DESIGN=read(BASE/"bands.json")


def progress_rows():
    for arm,_ in panels():
        yield dict(school_id=STUDY["school_id"],term=STUDY["term"],scenario_id=arm["scenario_id"],
                   run_id=DESIGN["version"]+"-registered",evidence_type=STUDY["evidence_type"],
                   status="registered",blocker="room_periods_only_no_students",
                   coverage=dict(**arm,protocol=digest(DESIGN)),artifact_path="university/homewood/bands.json")
