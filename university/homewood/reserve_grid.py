"""Declare the complete service targets without upgrading a real university result."""
from ..campus.protocol import digest
from ..campus.runner import read
from .observation import BASE, STUDY
from .review import panels

DESIGN = read(BASE / "reserve.json")


def progress_rows():
    for arm, _ in panels():
        if not arm["closed"]:
            continue
        for target in DESIGN["recovery_pct"]:
            yield dict(school_id=STUDY["school_id"], term=STUDY["term"], scenario_id=arm["scenario_id"],
                       run_id=f"{DESIGN['version']}-{target}-registered", evidence_type=STUDY["evidence_type"],
                       status="registered", blocker="room_periods_only_conditional_expansion",
                       coverage={**arm, "target": target, "protocol": digest(DESIGN)},
                       artifact_path="university/homewood/reserve.json")
