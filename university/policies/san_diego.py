"""UC San Diego CSE Fall 2026: match catalogue prefixes, then check course calendars independently."""
from collections import Counter
from datetime import date
import json
from pathlib import Path
import re

from . import _clock, _days, enrollment, load_profiles, offerings, teaching_dates


SCHOOL = "ucsd.edu"
FILE = Path(__file__).with_name("san-diego.json")


def metadata():
    data = json.loads(FILE.read_text("utf8"))
    if data["term"] != "2026-fall" or data["base"] != "https://cseweb.ucsd.edu/classes/fa26/":
        raise ValueError("Check source or term")
    if len(data["pages"]) != len(set(data["pages"])) or set(data["types"]) - set(data["pages"]):
        raise ValueError("Check directory entries")
    if {k for k, v in data["types"].items() if v == "confirmed"} != set(data["courses"]):
        raise ValueError("Check course page selection")
    return data


def _key(slug):
    raw = re.fullmatch(r"cse(\d+)([A-Z]?)-(\d{3})", slug)
    if not raw:
        raise ValueError("Unrecognized page key")
    return "CSE-" + raw[1].zfill(3) + raw[2], raw[3]


def pages():
    data = metadata()
    capacity = list(enrollment.sections(SCHOOL))
    for index, slug in enumerate(data["pages"], 1):
        code, prefix = _key(slug)
        matches = [r for r in capacity if r["course"] == code and r["section"] and
                   r["section"].split("-")[0] == prefix]
        matched = matches[0]["section"] if len(matches) == 1 else None
        yield dict(school_id=SCHOOL, term=data["term"], slug=slug, course=code, prefix=prefix,
                   index_row=index, source=data["base"] + slug + "/", index_source=data["index"],
                   retrieved=data["retrieved"], review=data["types"].get(slug, "redirect"),
                   matching_prefix=matched, matching_rows=len(matches), verified_registration_link=None)


def sections():
    """Use only explicit Fall 2026 pages and unique matches to the published lecture keys."""
    source = metadata()
    capacity = list(enrollment.sections(SCHOOL))
    for page in pages():
        if page["review"] != "confirmed":
            continue
        section = page["matching_prefix"]
        if page["matching_rows"] != 1 or not section or not section.endswith("-000-LE"):
            raise ValueError("No unique undergraduate lecture entry")
        row, = [r for r in capacity if (r["course"], r["section"]) == (page["course"], section)]
        if row["term"] != page["term"] or row["audience"] != "UG":
            raise ValueError("Check level or quarter")
        fact = source["courses"][page["slug"]]
        yield dict(page, section=section, section_max=row["section_max"], limit_source=row["source"],
                   limit_retrieved=row["version"], declared_programs=row["declared_programs"],
                   prerequisite_clauses=row["prerequisite_clauses"], approval_flag=row["approval_flag"],
                   coscheduled=row["coscheduled"], ug_basis="undergraduate_course_updates",
                   calendar_source=page["source"] + fact["schedule"],
                   secondary_source=page["source"] + fact["second"] if fact["second"] else None,
                   verified_eligibility=None, seat_available=None, registration_bundle_verified=None,
                   capacity_basis="target_only", common_seat_pool=None)


def _iso(short):
    return date.fromisoformat("2026-" + short).isoformat()


def meetings():
    """Course-level discussion windows are not separately numbered components or extra seats."""
    info = metadata()
    locations = {(r["building"], r["room"]): r for r in offerings.rooms(SCHOOL)}
    for row in sections():
        facts = info["courses"][row["slug"]]
        for role in ("lecture", "discussion"):
            days, start, end, raw, room = facts[role]
            _clock(start, end)
            _days(days)
            building = "Warren Lecture Hall" if raw == "WLH" else raw
            reference = locations.get((building, room))
            lecture = role == "lecture"
            dates = list(map(_iso, facts["scheduled"])) if lecture else []
            if any("MTWRFSU"[date.fromisoformat(d).weekday()] not in days for d in dates):
                raise ValueError("Course date does not match regular pattern")
            if dates != sorted(set(dates)):
                raise ValueError("Check lecture dates")
            record = dict(row)
            record.update(
                lecture_section=row["section"], section=row["section"] if lecture else None,
                section_max=row["section_max"] if lecture else None,
                capacity_basis=row["capacity_basis"] if lecture else None, component=role,
                days=days, start=start, end=end, timezone="America/Los_Angeles",
                building=building, room=room, raw_building=raw,
                abbreviation_source=info["abbr"] if raw == "WLH" else None,
                room_reference=reference, nominal_capacity=reference["capacity"] if reference else None,
                dates=dates or None, first=dates[0] if dates else None, last=dates[-1] if dates else None,
                date_basis="explicit_course_plan" if dates else None, attendance_required=None,
                assignable_room=None, verified_occupancy=None)
            yield record


def events():
    """Course page evidence, excluding release dates, deadlines and registration dates."""
    data = metadata()
    for row in sections():
        course = data["courses"][row["slug"]]
        fields = dict(school_id=SCHOOL, term=data["term"], course=row["course"], section=row["section"],
                      retrieved=row["retrieved"], source=row["calendar_source"])
        for role in ("scheduled", "holiday", "pending", "canceled", "midterm", "final"):
            if role == "midterm":
                dates = [course[role]]
            elif role == "final":
                dates = [course[role][0]]
            else:
                dates = course[role]
            for d in dates:
                start = end = place = None
                basis = None
                if role == "final":
                    _, start, end, place = course[role]
                    if start:
                        _clock(start, end)
                        basis = "published"
                if role == "scheduled":
                    _, start, end, _, _ = course["lecture"]
                    basis = "lecture_clock"
                yield dict(fields, date=_iso(d), role=role, start=start, end=end, place=place, clock_basis=basis)


def calendar_audit():
    """Compare the campus week pattern with published course dates; no inferred student attendance."""
    profile = load_profiles()[SCHOOL]
    all_events = list(events())
    for row in meetings():
        if row["component"] != "lecture":
            continue
        school_dates = set(teaching_dates(profile, row["days"]))
        labels = {}
        for event in all_events:
            if event["course"] != row["course"] or event["role"] == "final":
                continue
            if event["date"] in labels:
                raise ValueError("Duplicate event role")
            labels[event["date"]] = event["role"]
        planned = set(row["dates"])
        missing = school_dates - planned
        yield dict(course=row["course"], campus_count=len(school_dates), planned_count=len(planned),
                   only_on_course_plan=sorted(planned - school_dates),
                   campus_only={d: labels.get(d, "unexplained") for d in sorted(missing)},
                   course_source=row["calendar_source"], school_source=profile["sources"][
                       profile["calendar"]["source"]]["url"], attendance_verified=None)


def summarize():
    index = list(pages())
    rows = list(meetings())
    lectures = [r for r in rows if r["component"] == "lecture"]
    reported = list(enrollment.sections(SCHOOL))
    available = {(r["course"], r["matching_prefix"]) for r in index if r["matching_prefix"]}
    unmatched = [(r["course"], r["section"]) for r in reported if (r["course"], r["section"]) not in available]
    return dict(homepage_rows=len(index), capacity_table_rows=len(reported), prefix_matches=len(available),
                homepage_review=dict(Counter(r["review"] for r in index)),
                homepage_unmatched=[r["slug"] for r in index if not r["matching_prefix"]],
                course_update_unmatched=unmatched, lecture_sections=len(lectures),
                timed_intervals=len(rows), dated_intervals=sum(bool(r["dates"]) for r in rows),
                room_references=sum(r["nominal_capacity"] is not None for r in rows),
                target_limits=sum(r["section_max"] is not None for r in lectures),
                dated_with_limit_and_room=sum(r["section_max"] is not None and r["nominal_capacity"] is not None
                                              and bool(r["dates"]) for r in lectures),
                lecture_dates=sum(len(r["dates"]) for r in lectures),
                event_types=dict(Counter(r["role"] for r in events())),
                verified_enrollment=None, verified_registration_bundles=None)


def progress_rows():
    yield dict(school_id=SCHOOL, term="2026-fall", scenario_id="cse_schedule_cases",
               run_id="ucsd-cse-calendar-v1-20261220", evidence_type="real_partial",
               status="reference_only", blocker="limits_are_targets_no_verified_registration_links",
               artifact_path="university/policies/SAN_DIEGO.md", coverage=summarize())


if __name__ == "__main__":
    print(json.dumps([*progress_rows(), *calendar_audit()], indent=2))
