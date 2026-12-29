"""Aggregate journalism instruction evidence. No scheduling inputs are emitted."""

import json
from pathlib import Path

RELEASE = Path(__file__).resolve().parent


def read(name):
    return json.loads((RELEASE / name).read_text(encoding="utf-8"))


def progress_rows():
    """Emit one historical reference per institution and period."""
    from .audit import verify

    result = verify()
    for (school, term), coverage in result.items():
        yield {
            "school_id": school,
            "term": term,
            "scenario_id": "journalism_unit_published_instruction",
            "run_id": "acejmc-aggregates-v1",
            "evidence_type": "real_partial",
            "status": "reference_only",
            "coverage": coverage,
            "blocker": "unit_aggregates_only_no_original_requests_or_verified_instructor_availability",
            "artifact_path": "university/census/teaching_load/facts.json",
        }
