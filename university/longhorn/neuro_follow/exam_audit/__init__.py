"""Trace UT Fall 2026 P92 clock holds. No permission or seat is inferred."""

from pathlib import Path

from ....campus.protocol import digest
from ....campus.runner import read
from ....policies import austin_bio_flex as p99, austin_finals as p92
from .. import require

BASE = Path(__file__).resolve().parent
ARCHIVE = BASE / "evidence.json"
PAGES = {"17415943": (1, 4, 6), "17415946": (1, 4, 6), "17365981": (2, 3),
         "17363246": (3, 7), "17364716": (9, 10), "17364719": (9, 10), "17364720": (9, 10)}


def doc(fact):
    key = fact["source"].rstrip("/").split("/")[-1]
    require(key.isdecimal() and fact["source"] == p92.ROOT + key + "/", "Changed official link")
    return key


def policies():
    return {doc(f): f for f in p92.unresolved()}


def completed():
    return [(tag, f) for tag, gen in (("P92", p92.finals), ("P99", p99.finals)) for f in gen()]


def progress_rows():
    from .audit import load
    metadata = load()
    items = list(metadata["papers"].values())
    yield dict(school_id="utexas.edu", term="2026-fall", scenario_id="ut_p92_rechecked_final_intervals",
               run_id="austin-neuro-final-lookup-v1", evidence_type="real_partial", pass_95=None,
               artifact_path="university/longhorn/neuro_follow/exam_audit/README.md",
               status="reference_only", blocker="no_section_assignment_from_registrar",
               coverage=dict(syllabus_links=len(items), different_pdfs=len({d["sha256"] for d in items}),
                             incomplete_or_contradictory_numbers=sum(len(d["indices"]) for d in items),
                             authoritative_exam_stock=None, registrar_lookup_assignment=None))
