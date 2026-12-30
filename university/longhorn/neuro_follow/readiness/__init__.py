"""Partial identification on the frozen UT course assignments. No optimization or credentials."""

from pathlib import Path

from ....campus.protocol import digest
from ....campus.runner import read
from .. import require

BASE = Path(__file__).resolve().parent
VERSION = "austin-neuro-fixed-assessment-screen-v1"
EVENT_MODES = {
    "in_person_explicit": {"recording_note", "unspecified"},
    "in_person_dated": {"recording_note", "unspecified", "choice"},
    "in_person_all": {"recording_note", "unspecified", "choice", "access", "heading", "no_clause_found"},
}
SCREENS = ("principal", "retake", "spacing", "combined", "all_duties", *EVENT_MODES)


def progress_rows():
    from .screen import check
    for entry in check():
        edition, phase, margin = entry["key"]
        n, q, k = entry["N"], entry["q"], entry["K"]
        yield dict(school_id="utexas.edu", term="2026-fall", evidence_type="public_simulation",
                   run_id=VERSION, scenario_id=f"fixed-review-{edition}-{phase}-walk{margin:02}-n{n:03}-q{q:02}",
                   status="reference_only", N=n, K=None, pass_95=None, hard_violations=None,
                   blocker="exam_and_event_holds_no_verified_all_duties",
                   artifact_path="university/longhorn/neuro_follow/readiness/bounds.json",
                   coverage=dict(previous_service=k, previous_quota=q,
                                 primary_known=entry["bounds"]["principal"]["clear"],
                                 primary_pending=entry["bounds"]["principal"]["pending"],
                                 primary_conflict=entry["bounds"]["principal"]["conflict"],
                                 optional_conflict=entry["bounds"]["retake"]["conflict"],
                                 workload_pair=entry["bounds"]["spacing"]["conflict"],
                                 complete_evidence_lower=entry["bounds"]["all_duties"]["clear"],
                                 complete_evidence_upper=entry["bounds"]["all_duties"]["upper"],
                                 administrative_coverage=None, actual_event_seats=None))
