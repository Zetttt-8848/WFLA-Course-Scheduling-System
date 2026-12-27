"""P94. UT Austin UGS registrations in the Fall 2026 syllabus index only."""
from __future__ import annotations

from collections import Counter
import json

from . import austin, austin_finals

ROOT = austin_finals.ROOT
# Exact numbers only. No interpolation through gaps such as 69185.
SECTIONS = {
    "17361863": ("67504",),
    "17371174": ("67474",),
    "17401158": ("67849",),
    "17370043": ("67851", "67852", "67853"),
    "17364071": ("68034",),
    "17364696": ("68542", "68543", "68544"),
    "17375408": ("68572", "68573", "68574"),
    "17363629": ("69181", "69182", "69183", "69184", "69186", "69187"),
}
EXTERNAL = ("67444", "68709", "69189")
COURSES = ("UGS 302", "UGS 303")
UGS302 = ("67444", "67474", "67504")
FRIDAY = {"67851": ("12:00", "12:50"), "67852": ("11:00", "11:50"), "67853": ("13:00", "13:50")}


def _slot(days, start, end, building, room, page, role="lecture"):
    return dict(days=days, start=start, end=end, building=building, room=room, page=page,
                component=role, dates=austin.regular_dates(days), date_basis="regular_weekday_projection",
                teacher=None, capacity=None, room_release=None)


def records():
    """Instruction end is not a verified room-release time. Unknowns remain explicit."""
    for doc, group in SECTIONS.items():
        for u in group:
            evidence = []
            notes = []
            if u in FRIDAY:
                evidence = [_slot("MW", "11:00", "11:50", "BUR", "134", 1),
                            _slot("F", *FRIDAY[u], "BUR", "228", 1, "discussion")]
            elif doc == "17363629":
                evidence = [_slot("TR", "09:30", "11:00", "CAL", "100", 1),
                            _slot("F", None, None, None, None, 1, "discussion")]
                notes.append("friday_section_clock_and_site_missing")
            elif doc == "17375408":
                evidence = [_slot("MW", "14:00", "15:00", "SZB", "3.814", 1),
                            _slot("F", None, None, "MEZ", "2.122", 1, "discussion")]
                evidence[1]["candidate_starts"] = ["14:00", "15:00", "16:00"]
                notes.append("friday_starts_without_crosswalk_or_ends")
            elif doc == "17364071":
                evidence = [_slot("TR", "09:30", "11:00", "BUR", "108", 1)]
                notes.append("other_components_not_confirmed")
            elif doc == "17401158":
                evidence = [_slot("MW", "13:00", "14:30", None, None, 1)]
                notes.append("extended_events_and_possible_weekly_omissions")
            elif doc == "17364696":
                evidence = [_slot("MW", None, None, None, None, 2),
                            _slot("F", None, None, None, None, 2, "discussion")]
                notes.append("weekdays_only")
            else:
                notes.append("regular_clock_missing")
            yield dict(unique=u, course="UGS 302" if u in UGS302 else "UGS 303", term="2026-fall",
                       meetings=evidence, notes=notes, source=ROOT+doc+"/", indexed=True,
                       lecture_and_discussion_clocks=u in FRIDAY, staff_confirmed=None,
                       eligibility=None, seats=None, registration_confirmed=None)
    for u in EXTERNAL:
        yield dict(unique=u, course="UGS 302" if u in UGS302 else "UGS 303", term="2026-fall",
                   meetings=[], notes=["external_link_not_verified"], source=None, indexed=True,
                   lecture_and_discussion_clocks=False, staff_confirmed=None,
                   eligibility=None, seats=None, registration_confirmed=None)


def final():
    """This UGS 302 final conflicts with CS 312, but the regular class clock is unknown."""
    return dict(date="2026-12-10", days="R", start="08:00", end="10:00", numbers=["67474"],
                page=8, source=ROOT+"17371174/", room=None, course="UGS 302", kind="syllabus")


def crosswalk(rows, docs):
    """Return index-only and print-only facts. Never declare an addition or cancellation effective."""
    earlier = {q["unique"]: q for q in rows if q["course"] in COURSES}
    later = {q["unique"]: q for q in docs if q["course"] in COURSES}
    additions = {q["unique"]: q for q in records()}
    if later.keys()-earlier.keys() != additions.keys():
        raise ValueError("New UGS numbers differ from the P87 edition")
    for u, q in sorted(additions.items()):
        other = later[u]
        if (q["course"] != other["course"] or q["term"] != other["term"]
                or (q["source"] and other["url"] != q["source"])
                or (not q["source"] and other["kind"] != "simple_syllabus")):
            raise ValueError("Check UGS source link")
        yield dict(q, presence="index_only")
    missing = sorted(earlier.keys()-later.keys())
    if Counter(earlier[u]["course"] for u in missing) != {"UGS 302": 12, "UGS 303": 30}:
        raise ValueError("Earlier UGS set changed")
    for u in missing:
        q = earlier[u]
        yield dict(unique=u, course=q["course"], term="2026-fall", presence="print_only",
                   source=austin.PDF, page=q["page"], indexed=False, cancellation=None)


def summary():
    rows = list(records())
    return dict(index_only_by_course=dict(Counter(q["course"] for q in rows)),
                unique_documents=len(SECTIONS), external_unverified=len(EXTERNAL),
                with_timed_main=sum(any(m["start"] for m in q["meetings"]) for q in rows),
                with_timed_main_and_site=sum(any(m["start"] and m["room"] for m in q["meetings"]) for q in rows),
                with_paired_clocks=len(FRIDAY), print_only=42, verified_cancellations=None,
                confirmed_seat_rights=None)


def progress_rows():
    yield dict(school_id="utexas.edu", term="2026-fall", scenario_id="ut_ugs_syllabus_only",
               run_id="austin-signature-p94-20261226", evidence_type="real_partial",
               artifact_path="university/policies/AUSTIN_SIGNATURE.md", status="reference_only",
               blocker="partial_component_timing_and_missing_authorization", coverage=summary())


if __name__ == "__main__":
    print(json.dumps(summary(), indent=2))
