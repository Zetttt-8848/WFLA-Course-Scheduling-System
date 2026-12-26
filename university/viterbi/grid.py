"""Freeze conditions before seeing joint outcomes."""
from itertools import product
from pathlib import Path

from ..campus.protocol import digest
from ..campus.runner import read


BASE=Path(__file__).parent
DESIGN=read(BASE/"design.json")


def cases():
    for cohort,gap,bg in product(DESIGN["cohort"],DESIGN["gap_minutes"],DESIGN["background"]):
        level=DESIGN["background"][bg]
        yield dict(cohort=cohort,gap=gap,background=bg,N=cohort+16*level["math_per_discussion"]+level["ise382"],
                   scenario_id=f"ise-{cohort}-minutes-{gap}-{bg}")


def progress_rows():
    for case in cases():
        for method in DESIGN["methods"]:
            yield dict(school_id=DESIGN["school_id"],term=DESIGN["term"],scenario_id=case["scenario_id"],
                 run_id=DESIGN["id"]+"-registered-"+method,evidence_type=DESIGN["evidence_type"],
                 N=case["N"],coverage=dict(**case,study=digest(DESIGN),method=method),
                 status="registered",blocker="conditional_16_unit_request_no_actual_roster_or_permissions",
                 artifact_path="university/viterbi/design.json")
