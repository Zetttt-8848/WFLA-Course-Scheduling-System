"""P97. UT Austin 2026 fall UGS 303 orientation, delivery modes and dated extra sessions."""
from __future__ import annotations

from collections import Counter
from copy import deepcopy
from datetime import date
import json

from . import DAYS, austin, austin_neuro, austin_revisions

ROOT = austin_revisions.ROOT
SLEEP = ROOT+"17363072/"
TANGO = ROOT+"17364429/"
SEMINARS = {
    "68710": ("08:00", "09:00", "SZB", "2.814"),
    "68715": ("09:00", "10:00", "SZB", "2.814"),
    "68720": ("10:00", "11:00", "SZB", "2.814"),
    "68725": ("08:00", "09:00", "JES", "A215A"),
    "68730": ("09:00", "10:00", "JES", "A215A"),
    "68735": ("10:00", "11:00", "JES", "A215A"),
    "68740": ("11:00", "12:00", "SZB", "2.222"),
    "68745": ("12:00", "13:00", "SZB", "2.222"),
    "68750": ("13:00", "14:00", "SZB", "2.222"),
}
RELATED = "68710"   # Named explicitly in the shared syllabus, P87 own link is external.
ORIENTATION = ("2026-08-25", "2026-08-27")
LECTURE = ("09-01", "09-08", "09-15", "09-22", "09-29", "10-06",
           "10-13", "10-20", "10-27", "11-10", "11-17")
RECORDED = ("09-03", "09-10", "09-24", "10-08", "10-15", "11-19")
WRITING = ("09-17", "10-01", "10-22", "10-29", "11-05", "11-12")
DISCUSSION = ("09-04", "09-11", "09-18", "09-25", "10-02", "10-09",
              "10-23", "10-30", "11-06", "11-13")
NO_MEETING = ("08-28", "10-16", "11-20", "12-01", "12-03", "12-04")


def calendar():
    """Syllabus pp.6–7. A weekday/date contradiction remains unresolved."""
    for when in ORIENTATION:
        yield dict(date=when, role="orientation_choose_one", source=SLEEP, page=6)
    for kind, dates in (("lecture", LECTURE), ("recorded", RECORDED), ("writing_release", WRITING),
                        ("discussion", DISCUSSION), ("no_regular_session", NO_MEETING)):
        for md in dates:
            yield dict(date="2026-"+md, role=kind, source=SLEEP, page=6 if md <= "10-15" else 7)
    yield dict(date="2026-11-02", role="lecture_weekday_conflict", source=SLEEP, page=7,
               printed_weekday="T", actual_weekday="M", alternative_date="2026-11-03")


def projections(rows, *, first, november, clock, include_related=False):
    """Conditional student attendance only. Does NOT establish new room availability.

    Require all assumptions explicitly. No default choice silently changes a date.
    """
    if first not in ORIENTATION or november not in ("hold_both", "use_tuesday", "use_calendar_date"):
        raise ValueError("Specify orientation and disputed November day treatment")
    if clock not in ("hold_90", "contact_50"):
        raise ValueError("Specify Tuesday duration assumption")
    target = set(SEMINARS) if include_related else set(SEMINARS)-{RELATED}
    result, found = [], set()
    for row in rows:
        u = row["unique"]
        if u not in target:
            result.append(row)
            continue
        r = deepcopy(row)
        a, b = r["meetings"]
        if (r["course"] != "UGS 303" or u in found
                or tuple(a[k] for k in ("days", "start", "end", "building", "room"))
                != ("TR", "09:30", "11:00", "GAR", "0.102") or b["days"] != "F"
                or tuple(b[k] for k in ("start", "end", "building", "room")) != SEMINARS[u]
                or a["dates"] != austin.regular_dates("TR") or b["dates"] != austin.regular_dates("F")):
            raise ValueError("Use original P82 components")
        found.add(u)
        lectures = [first] + ["2026-"+x for x in LECTURE]
        if november != "use_tuesday":
            lectures.append("2026-11-02")
        if november != "use_calendar_date":
            lectures.append("2026-11-03")
        for m, dates in ((a, sorted(lectures)), (b, ["2026-"+x for x in DISCUSSION])):
            m.update(dates=dates, date_basis="syllabus_with_explicit_assumptions",
                     document=SLEEP, staffing_reconfirmed=None)
            if "candidate_dates" in m:
                m.update(candidate_dates=dates, candidate_basis=m["date_basis"])
        a.update(days="".join(d for d in DAYS if any(DAYS[date.fromisoformat(day).weekday()] == d
                                                      for day in lectures)),
                 end="11:00" if clock == "hold_90" else "10:20", room_end="11:00",
                 orientation=first, november=november, duration_scenario=clock,
                 orientation_room_and_duration_verified=None)
        r.update(syllabus_update="related" if u == RELATED else "direct",
                 registration_change_authorized=None, internal_overlap=list(austin_neuro.conflicts(r)))
        result.append(r)
    if found != target:
        raise ValueError("Supply all targeted UGS rows")
    return result


def campus_events():
    """UGS 303 67885, pp.3–6. On-campus events, not extra seats or enrollment rights."""
    for md, start, location in (("09-25", "19:00", "Texas Union, Quadrangle Room"),
                                ("10-23", "19:00", "Blanton Museum"),
                                ("11-15", "19:00", "Texas Union, Quadrangle Room"),
                                ("12-05", "18:00", "Texas Union, Quadrangle Room")):
        yield dict(unique="67885", date="2026-"+md, start=start, end="22:00", site=location,
                   room_key=None, capacity=None, attendance_expected=True, source=TANGO, page=6,
                   event_waiver_confirmed=None)


def attendance():
    return dict(unique="67885", source=TANGO, pages=[3, 4, 6],
                monthly_minimum={"2026-09": 2, "2026-10": 2, "2026-11": 2},
                confirmed_additional_dates=None, canceled_due_to_cs_exam=None,
                ordinary_seminar_or_class_absences_without_point_deduction=2,
                advance_notification_expected=True, automatic_registration_conflict_waiver=None)


def verify(rows, docs):
    by_id = {q["unique"]: q for q in docs}
    for u in SEMINARS:
        if u == RELATED:
            if by_id[u]["kind"] != "simple_syllabus":
                raise ValueError("Check related record")
        elif by_id[u]["url"] != SLEEP:
            raise ValueError("Check group links")
    if by_id["67885"]["url"] != TANGO:
        raise ValueError("Check 67885 link")
    selected = projections(rows, first=ORIENTATION[0], november="hold_both",
                           clock="hold_90", include_related=True)
    group = next(r for r in selected if r["unique"] == "67885")
    m = group["meetings"][1]
    if tuple(m[k] for k in ("days", "start", "end", "building", "room")) != (
            "W", "18:00", "20:00", "GEA", "127"):
        raise ValueError("Recheck Wednesday slot")
    return True


def summary():
    return dict(direct_numbers=8, related_numbers=1, roles=dict(Counter(e["role"] for e in calendar())),
                conflicting_tuesday_weekdays=1, alternative_durations_minutes=[50, 90],
                on_campus_events=len(list(campus_events())), monthly_minimum_events=6,
                registration_waiver=None, confirmed_room_release=None)


def progress_rows():
    yield dict(school_id="utexas.edu", term="2026-fall", scenario_id="ut_ugs_attendance_modes",
               run_id="austin-ugs-dates-p97-20261226", evidence_type="real_partial",
               artifact_path="university/policies/AUSTIN_UGS_DATES.md", status="reference_only",
               blocker="orientation_clock_november_date_and_room_release_unconfirmed", coverage=summary())


if __name__ == "__main__":
    print(json.dumps(summary(), indent=2))
