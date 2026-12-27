"""Keep this review separate from training calendars and measured personal load."""
from __future__ import annotations

from json import loads

from ...verify import require
from .report import files, index


def progress_rows():
    artifacts = files()
    for filename, text in artifacts.items():
        require((index.ROOT / filename).read_text("utf8") == text, f"Stale workload review {filename}")
    item = loads(artifacts["summary.json"])
    yield dict(school_id=item["school"], term="2026-fall", scenario_id="architecture_linked_teaching_windows",
               run_id="usc-architecture-workload-20261227", evidence_type=item["designation"],
               N=None, K=None, pass_95=None, hard_violations=None, status="reference_only",
               coverage=dict(plans=item["plans"], semesters=item["semesters"], **item["counts"]),
               blocker="published_unit_reference_only_no_individual_workload_or_actual_attendance",
               artifact_path="university/catalogs/pathways/usc_arch_load/README.md")
