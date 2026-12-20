"""Boston University CAS CS fall sections, dated exams and enrollment checks."""
from collections import Counter
from datetime import date
import json
from pathlib import Path
import re

from . import _clock, _days, load_profiles, teaching_dates
from .offerings import rooms

DATA = Path(__file__).with_name("boston-fall.json")


def metadata():
    data = json.loads(DATA.read_text("utf8"))
    if (data["term"], data["school_id"]) != ("2026-fall", "bu.edu"):
        raise ValueError("Check edition")
    for course, facts in data["courses"].items():
        if not re.fullmatch(r"CAS CS \d{3}", course) or facts["source"] != (
                "https://www.bu.edu/academics/cas/courses/cas-cs-" + course[-3:] + "/"):
            raise ValueError("Invalid BU link")
    return data


def meetings(*, include_exam_windows=False):
    """One published timetable entry, excluding explicitly identified exam reservations by default."""
    data = metadata()
    db = {r["building"] + " " + r["room"]: r for r in rooms("bu.edu")}
    for course, facts in data["courses"].items():
        for r in facts["rows"]:
            _days(r["days"])
            _clock(r["start"], r["end"])
            role = r["role"]
            if role == "exam_window":
                if any(r[k] != v for k, v in facts["exam_window"].items()) or r["room"]:
                    raise ValueError("Review exam classification")
                if not include_exam_windows:
                    continue
            date_key = {"lecture": "lecture_dates", "lab_candidate": "lab_dates",
                        "exam_window": "exam_dates"}.get(role)
            dates = facts.get(date_key)
            if dates and (dates != sorted(set(dates)) or
                          any(date.fromisoformat(t).year != 2026 for t in dates)):
                raise ValueError("Review dated calendar")
            ref = db.get(r["room"])
            yield dict(r, course=course, school_id=data["school_id"], term=data["term"],
                       source=facts["source"], retrieved=data["retrieved"],
                       syllabus=facts.get("syllabus"), component_requirement=facts["component_requirement"],
                       planned_dates=dates, date_basis=("syllabus_component_candidate" if dates and
                       role == "lab_candidate" else "syllabus" if dates else None),
                       first=dates[0] if dates else None, last=dates[-1] if dates else None,
                       room_evidence=ref, room_capacity=ref["capacity"] if ref else None,
                       verified_room=None, seat_available=None, section_max=None, eligibility_verified=None)


def calendar_check():
    """Compare the published lecture or lab dates to an independent calendar expansion."""
    cal = load_profiles()["bu.edu"]
    checked = set()
    for m in meetings():
        if not m["planned_dates"]:
            continue
        key = (m["course"], m["role"], m["days"])
        if key in checked:
            continue
        checked.add(key)
        baseline = set(teaching_dates(cal, m["days"], start=m["start"], end=m["end"]))
        plan = set(m["planned_dates"])
        yield dict(course=m["course"], role=m["role"], days=m["days"], calendar=len(baseline),
                   plan=len(plan), plan_only=sorted(plan - baseline), calendar_only=sorted(baseline - plan),
                   source=m["syllabus"], calendar_source=cal["sources"][cal["calendar"]["source"]]["url"])


def candidates():
    """Show all pairs for courses with independent lecture identification, including clashes."""
    rows = list(meetings())
    for a in rows:
        if a["role"] != "lecture":
            continue
        for b in rows:
            if b["course"] != a["course"] or b["role"] != "lab_candidate":
                continue
            overlap = set(a["days"]).intersection(b["days"])
            clash = bool(overlap and a["start"] < b["end"] and b["start"] < a["end"])
            yield dict(course=a["course"], lecture=a["section"], candidate=b["section"],
                       overlap_weekly=clash, pair_authorized=None, seat_available=None,
                       lecture_source=a["syllabus"], section_source=b["source"])


def review(course, *, completed=None, permission=None, school=None, before_term=None):
    if isinstance(completed, str) or any(x is not None and type(x) is not bool
                                         for x in (permission, before_term)):
        raise ValueError("Check anonymous attributes")
    facts = metadata()["courses"][course]
    prior = set(completed or ())
    flags = []
    if facts.get("prior") and not (permission and "instructor_permission" in facts.get("exceptions", [])):
        if completed is None:
            flags.append("confirm_prior_courses")
        elif any(not prior.intersection(group) for group in facts["prior"]):
            if facts.get("notes_prior") and all(prior.intersection(group) for group in facts["notes_prior"]):
                flags.append("prerequisite_sources_disagree")
            else:
                flags.append("missing_prerequisite_or_exception")
    if facts.get("reserved_for") and before_term is not False:
        if before_term is None:
            flags.append("confirm_reservation_window")
        if school not in facts["reserved_for"]:
            flags.append("check_reserved_group" if school is None else "outside_listed_group")
    return dict(checks=flags, source=facts["source"], paired=facts["component_requirement"],
                exam_window=facts.get("exam_window"), eligibility_verified=None, seat_available=None)


def summarize():
    courses = metadata()["courses"]
    full = list(meetings(include_exam_windows=True))
    regular = list(meetings())
    pairs = list(candidates())
    return {"courses": len(courses), "source_rows": len(full), "regular_intervals": len(regular),
            "section_codes_within_course": len({(r["course"], r["section"]) for r in regular}),
            "roles": dict(Counter(r["role"] for r in full)),
            "explicit_component_requirements": sum(bool(r["component_requirement"]) for r in courses.values()),
            "exam_window_courses": sum(bool(r.get("exam_window")) for r in courses.values()),
            "lecture_sections_with_dates": sum(bool(r["planned_dates"]) and r["role"] == "lecture"
                                               for r in regular),
            "pairs": len(pairs), "weekly_clashes": sum(p["overlap_weekly"] for p in pairs),
            "room_matches": sum(r["room_capacity"] is not None for r in regular),
            "verified_enrollment": None}


def progress_rows():
    yield dict(school_id="bu.edu", term="2026-fall", scenario_id="boston_cs_schedule",
               run_id="boston-cs-v1-20261220", evidence_type="real_partial", status="reference_only",
               blocker="no_verified_lab_linkage_or_seat_limit",
               artifact_path="university/policies/BOSTON.md", coverage=summarize())


if __name__ == "__main__":
    print(json.dumps({"progress": list(progress_rows()), "calendars": list(calendar_check())}, indent=2))
