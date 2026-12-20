"""Separate registration windows, teaching plans and assessments for four USC courses."""
from collections import Counter
from datetime import date
import json
from pathlib import Path

from . import _clock, load_profiles, teaching_dates
from . import usc

DATA = Path(__file__).with_name("usc-cases.json")


def metadata():
    raw = json.loads(DATA.read_text("utf8"))
    if (raw["school_id"], raw["term"], raw["parent_edition"]) != ("usc.edu", "2026-fall", "engineering"):
        raise ValueError("Check USC course edition")
    return raw


def _week(day, first):
    return (date.fromisoformat(day) - date.fromisoformat(first)).days // 7 + 1


def components():
    """Weekly slots are retained. Candidate dates are program/calendar projections only."""
    data = metadata()
    src = data["sources"]
    cal = load_profiles()["usc.edu"]
    rooms = {r["building"] + " " + r["room"]: r for r in usc.rooms("UPC")}
    for r in usc.meetings(data["parent_edition"]):
        if r["course"] not in data["courses"]:
            continue
        cfg = data["courses"][r["course"]]
        if r["intervals_in_section"] != 1 or not r["fixed"]:
            raise ValueError("Review linked snapshot")
        role = r["component"].lower()
        dates = candidate = room = source = None
        daily = list(teaching_dates(cal, r["days"], start=r["start"], end=r["end"]))
        if role == "lecture":
            basis = "calendar_projection"
            candidate = daily.copy()
            evidence = cfg["lecture_source"]
        elif role == "lab":
            evidence = cfg["lab_source"]
            if "lab_dates" in cfg:
                dates = cfg["lab_dates"]
                basis = "course_lab_dates"
            else:
                candidate = [d for d in daily if _week(d, cal["calendar"]["first"]) in cfg["lab_instruction_weeks"]]
                basis = "program_weeks_calendar_projection"
        elif role == "quiz":
            if cfg["quiz"] != r["section"]:
                raise ValueError("Check quiz section")
            evidence = {"CSCI 102": "cs102_schedule", "CSCI 103": "cs103_work",
                        "CSCI 104": "cs104_schedule", "EE 109": "ee109_syllabus"}[r["course"]]
            known = sorted(e["date"] for e in data["events"] if e["course"] == r["course"] and e["kind"] == "quiz")
            if cfg["quiz_use"] == "explicitly_two_only":
                basis, dates = "explicit_quiz_use_only", known
            else:
                basis = "partial_evening_evidence" if known else "no_evening_assessment_evidence"
                candidate = known or None
        else:
            raise ValueError("Unexpected component")
        if role in ("lecture", "lab"):
            room = cfg.get(role + "s", {}).get(r["section"])
            source = cfg.get(role + "_room_source") if room else None
        ref = rooms.get(room)
        if dates and set(dates) - set(daily):
            raise ValueError("Check calendar disagreement")
        yield dict(r, calendar_dates=daily, dates=dates, candidate_dates=candidate, date_basis=basis,
                   date_source=src[evidence], calendar_source=cal["sources"][cal["calendar"]["source"]]["url"],
                   room=room, room_source=src[source] if source else None, room_basis=cfg["room_basis"] if room else None,
                   room_capacity=ref["capacity"] if ref else None, room_capacity_source=ref["source"] if ref else None,
                   room_service=None, quiz_use=cfg["quiz_use"] if role == "quiz" else None,
                   remote_dates=cfg.get("lab_remote") if role == "lab" else None)


def events():
    """One assessment per course event. In-class tests are embedded, not additional meetings."""
    data = metadata()
    records = list(components())
    room_db = {r["building"] + " " + r["room"]: r["capacity"] for r in usc.rooms("UPC")}
    for item in data["events"]:
        day = date.fromisoformat(item["date"])
        if item["start"] and item["end"]:
            _clock(item["start"], item["end"])
        matched = [r for r in records if r["course"] == item["course"] and r["component"].lower() == item["kind"]]
        if item["kind"] != "final" and (not matched or any(item["date"] not in r["calendar_dates"] for r in matched)):
            raise ValueError("Check event/registration correspondence")
        if item["kind"] == "final" and day.month != 12:
            raise ValueError("Check special finals date")
        room_candidates = list(item["rooms"])
        if not room_candidates and item["kind"] == "lecture":
            room_candidates = sorted({r["room"] for r in matched if r["room"]})
        yield dict(item, school_id=data["school_id"], term=data["term"], retrieved=data["retrieved"],
                   section=matched[0]["section"] if len(matched) == 1 else None,
                   relevant_sections=[r["section"] for r in matched], source=data["sources"][item["source"]],
                   candidate_rooms=room_candidates, nominal_capacities={v: room_db.get(v) for v in room_candidates},
                   final_window_source=data["sources"]["finals"] if item["kind"] == "final" else None,
                   in_class=item["kind"] == "lecture", attendance_verified=None)


def deadlines():
    data = metadata()
    for item in data["deadlines"]:
        date.fromisoformat(item["date"])
        yield dict(item, source=data["sources"][item["source"]], school_id=data["school_id"],
                   term=data["term"], retrieved=data["retrieved"])


def _minutes(start, end):
    def n(t):
        return int(t[:2]) * 60 + int(t[3:])
    return n(end) - n(start)


def quiz_review():
    details = list(events())
    for r in components():
        if r["component"] != "Quiz":
            continue
        tests = [e for e in details if e["kind"] == "quiz" and r["section"] == e["section"]]
        scheduled = len(r["calendar_dates"])
        minutes = _minutes(r["start"], r["end"])
        only = r["quiz_use"] == "explicitly_two_only"
        yield dict(course=r["course"], section=r["section"], registration_dates=scheduled,
                   weekly_projection_minutes=scheduled * minutes, evening_tests_found=len(tests),
                   outside_window_count=sum(bool(e["end"] and e["end"] > r["end"]) for e in tests),
                   use_confirmed_limited=only, documented_test_minutes=sum(
                       e["duration_minutes"] for e in tests) if tests and all(e["duration_minutes"] for e in tests)
                   else None, limited_reserved_minutes=len(tests)*minutes if only else None,
                   actual_focus_minutes=None, source=r["source"],
                   evidence=sorted({r["date_source"], *(e["source"] for e in tests)}))


def summarize():
    rows = list(components())
    planned = list(events())
    return dict(courses=len(metadata()["courses"]), sections=len(rows), component_types=dict(
                Counter(r["component"] for r in rows)), room_references=sum(bool(r["room"]) for r in rows),
                room_with_nominal_capacity=sum(r["room_capacity"] is not None for r in rows),
                dated_component_plans=sum(bool(r["dates"]) for r in rows),
                assessments_by_type=dict(Counter(e["kind"] for e in planned)),
                assessments=len(planned), deadlines=len(list(deadlines())),
                verified_student_focus_minutes=None, verified_enrollment=None)


def progress_rows():
    yield dict(school_id="usc.edu", term="2026-fall", scenario_id="usc_assessment_windows",
               run_id="usc-cases-v1-20261220", evidence_type="real_partial", status="reference_only",
               blocker="four_course_subset_uses_are_not_all_verified",
               artifact_path="university/policies/USC_CASES.md", coverage=summarize())


if __name__ == "__main__":
    print(json.dumps(dict(progress=list(progress_rows()), quiz=list(quiz_review())), indent=2))
