"""Post-study evidence on the selected six-course schedules. No enrollment outcomes."""

from pathlib import Path

from ....campus.protocol import digest
from ....campus.runner import read
from ....policies import austin_cs312 as cs, austin_hb as hb
from .. import require

BASE = Path(__file__).resolve().parent
ARCHIVE = BASE / "selection.json"
VERSION = "austin-neuro-assessment-review-v1"
MISSING = "no_url"
ORDER = (("C S 312",), ("CH 301",), ("M 408C",), ("BIO 311C",), ("CH 104M",), ("UGS 302", "UGS 303"))


def progress_rows():
    from .audit import load
    info = load()
    items = info["sources"]
    yield dict(school_id="utexas.edu", term="2026-fall", scenario_id="ut_selected_assessment_coverage",
               run_id=VERSION, evidence_type="real_partial", pass_95=None, status="reference_only",
               artifact_path="university/longhorn/neuro_follow/assessments/README.md",
               blocker="incomplete_exam_clocks_and_nonexam_obligations",
               coverage=dict(selected_registration_numbers=sum(len(d["slots"]) for d in items.values()),
                             html_links=sum(d["source_type"] == "web" for d in items.values()),
                             pdf_links=sum(d["source_type"] == "pdf" for d in items.values()),
                             different_pdfs=len({d["sha256"] for d in items.values() if d["sha256"]}),
                             missing_index_numbers=len(items[MISSING]["slots"]),
                             actual_exam_room_and_seat_inventory=None))
