"""Individual Berkeley MATH discussion pages layered over the P69 panel records."""
from __future__ import annotations

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from . import berkeley_discussions as panel, berkeley_windows as windows, load_profiles, teaching_dates

CHECKED = "2026-12-26"
FILE = Path(__file__).with_name("berkeley-math-dates.json")
DIGEST = "f8f6f87ddf5ddd079ed55ca19a9e6d465516bd37f1f23c4c29b8fc3d58b78e03"


def _load():
    text = FILE.read_text(encoding="utf8")
    if sha256(text.encode()).hexdigest() != DIGEST:
        raise ValueError("Review child-page snapshot version")
    return json.loads(text)["checks"]


def _compare(records):
    """A panel and child page must agree. No propagation from lecture dates."""
    children = {c["class_number"]:c for v in panel._load()["parents"] for c in v["children"]}
    for data in records:
        r = data["row"]
        ccn = r["class_number"]
        other = children.pop(ccn,None)
        if not other or any(v != r[k] for k,v in other.items() if k != "meetings"):
            raise ValueError("Class ID or enrollment margin mismatch")
        slot = panel._period(r)
        if (r["units"] != 4 or not slot["first"] or slot["last"] < slot["first"]
                or any(slot[k] != v for k,v in panel._period(other).items() if k not in ("first","last"))):
            raise ValueError("Timing, place or units mismatch")
        yield ccn,data
    if children:
        raise ValueError("Not all child links checked")


def _dated(rows):
    children = dict(_compare(_load()))
    profile = load_profiles()["berkeley.edu"]
    notes = next(a for a in windows.attendance() if a["course"]=="MATH 54")
    for r in rows:
        if r["course"] not in panel.COURSES:
            yield r
            continue
        checked = children.pop(r["ccn"],None)
        is_child = r["component"]=="DIS"
        if bool(checked) != is_child:
            raise ValueError("Incomplete registration projection")
        if checked:
            direct = checked["row"]
            slot = panel._period(direct)
            r = dict(r,first=slot["first"],last=slot["last"],
                     units_display=direct["units"],units_source=direct["url"])
        special = is_child and r["lecture_ccn"] in notes["lecture_ccns"]
        skip = notes["no_discussion"] if special else ()
        baseline = tuple(d for d in teaching_dates(profile,r["days"]) if r["first"]<=d<=r["last"])
        dates = tuple(d for d in baseline if d not in skip)
        if special and dates[0] != notes["first_discussion"]:
            raise ValueError("Review first Math 54 discussion")
        yield dict(r,date_source=r["class_url"],date_checked=CHECKED,
                   date_retrieved=checked["retrieved"] if checked else r["retrieved"],
                   regular_dates=baseline,excluded_discussion_dates=skip,
                   candidate_dates=dates,course_calendar=notes["calendar"] if special else None,
                   observed_attendance=None,room_bookings_verified=None)
    if children:
        raise ValueError("Unjoined CCNs")


def meetings():
    """The four lectures and 60 discussions only."""
    yield from _dated(panel.meetings())


def enhanced():
    """P69 plus dates for all 60 secondary sections. Scope otherwise unchanged."""
    yield from _dated(panel.enhanced())


def quizzes():
    """Candidate 15-minute events within a discussion slot, never extra classes."""
    quizzes = [q for q in windows.discussion_quizzes() if q["course"] == "MATH 54"]
    for row in meetings():
        if row["course"] != "MATH 54" or row["component"] != "DIS":
            continue
        for q in quizzes:
            if q["date"] not in row["candidate_dates"] or row["parent_ccn"] not in q["lecture_ccns"]:
                raise ValueError("Quiz outside scheduled discussion")
            yield dict(q,section=row["section"],ccn=row["ccn"],lecture_ccn=row["parent_ccn"],
                       window_start=row["start"],window_end=row["room_end"],room=row["physical_room"],
                       date_source=row["date_source"],exact_clock=None)


def summary():
    rows = list(meetings())
    return dict(checked=CHECKED,meetings=len(rows),independent_child_checks=len(_load()),
                candidate_dates_before_exclusions=sum(len(r["regular_dates"]) for r in rows),
                candidate_dates_after_exclusions=sum(len(r["candidate_dates"]) for r in rows),
                candidates_by_course=dict(Counter(r["course"] for r in rows for _ in r["candidate_dates"])),
                discussion_quiz_dates=len({q["date"] for q in quizzes()}),
                quiz_placements=sum(1 for _ in quizzes()),actual_participants=None)


def progress_rows():
    yield dict(school_id="berkeley.edu",term="2026-fall",scenario_id="math53_54_child_dates",
               run_id="berkeley-math-dates-v1-20261226",evidence_type="real_partial",
               artifact_path="university/policies/BERKELEY_MATH_DATES.md",
               status="reference_only",blocker="published_dates_not_attendance",
               coverage=summary())


if __name__ == "__main__":
    print(json.dumps(summary(),indent=2))
