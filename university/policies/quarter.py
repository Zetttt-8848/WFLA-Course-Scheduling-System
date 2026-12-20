"""Fall 2026 UCLA and Dartmouth independent department evidence."""
from collections import Counter, defaultdict
from datetime import datetime
import json
from pathlib import Path
import re

from . import _clock, _days
from .offerings import rooms
from .quarter_sources import URL


DATA = Path(__file__).with_name("quarter-fall")
IDS = ("ucla.edu", "dartmouth.edu")


def rules(school):
    if school not in IDS:
        raise KeyError(school)
    return json.loads((DATA / "rules.json").read_text("utf8"))[school.split(".")[0]]


def metadata(school):
    if school not in IDS:
        raise KeyError(school)
    data = json.loads((DATA / (school + ".json")).read_text("utf8"))
    if data["school_id"] != school or data["term"] != "2026-fall":
        raise ValueError("Unexpected quarter evidence")
    if any(k not in URL or URL[k] != v["url"] for k, v in data["sources"].items()):
        raise ValueError("Unexpected department source")
    return data


def _ucla(data, rule):
    inventory = {(r["building"], r["room"]): r for r in rooms("ucla.edu")}
    for r in data["rows"]:
        space = inventory.get((rule["building"].get(r["building"]), r["room"]))
        if space is None:
            space = rule["additional_rooms"].get(r["building"] + " " + r["room"])
        r["room_evidence"] = space
        r["room_capacity"] = space["capacity"] if space else None
        r["room"] = r["building"] + " " + r["room"]
        code = r["course"].split()[-1]
        num = int(re.fullmatch(r"[CM]?(\d+)[A-Z]?", code)[1])
        r["undergraduate_band"] = "lower" if 1 <= num < 100 else "upper" if 100 <= num < 200 else None
        r["clock_basis"] = "daytime_interpretation" if r["source_key"] == "cs31" else "published"
        r["x_hour"] = None
        yield r


def _dartmouth(data, rule):
    for r in data["rows"]:
        raw = r["raw_time"]
        if raw in rule["blocks"]:
            slots = rule["blocks"][raw]
            basis = "official_period_code"
        elif raw in rule["nonstandard"]:
            slots = rule["nonstandard"][raw]
            basis = "department_clock"
        elif raw in {"Arrange", "Online students only"}:
            slots = []
            basis = "unknown"
        else:
            raise ValueError("Unknown Dartmouth time")
        days, start, end = slots[0] if slots else (None, None, None)
        if len(slots) == 2:
            _days(slots[1][0])
            _clock(*slots[1][1:])
        cross = rule["cross_listed"].get(r["course"])
        ug = r["undergraduate"]
        if bool(cross) != bool(ug and ug["cross_listing_heading"]):
            raise ValueError("Review changed course alias")
        yield dict(r, days=days, start=start, end=end, clock_basis=basis,
                   section=None, component=None, room_capacity=None,
                   x_hour=slots[1] if len(slots) == 2 else None,
                   cross_listed=cross, extra=rule["rules"].get(r["course"]))


def meetings(school):
    """One row per department line. X-hours are contingent, never mandatory by default."""
    data = metadata(school)
    rows = (_ucla if school == "ucla.edu" else _dartmouth)(data, rules(school))
    for row in rows:
        if row["days"]:
            _days(row["days"])
            _clock(row["start"], row["end"])
        src = data["sources"][row["source_key"]]
        yield dict(row, school_id=school, term=data["term"], source=src["url"],
                   retrieved=src["retrieved"], first=None, last=None,
                   eligibility_verified=None, seat_available=None, section_max=None)


def component_candidates():
    """Possible UCLA groupings by label only. Never return a certified bundle."""
    rows = list(meetings("ucla.edu"))
    by_course = defaultdict(list)
    for r in rows:
        if r["component"] == "LEC":
            by_course[r["course"]].append(r)
    for r in rows:
        if r["component"] != "DIS":
            continue
        lec = by_course[r["course"]]
        matching = [s for s in lec if s["section"] == r["section"][:-1]]
        yield {"course": r["course"], "discussion": r, "lecture": matching[0]
               if len(matching) == 1 else None, "lecture_options": len(lec),
               "verified_link": None}


def review_chem(number, when, *, departmental=None, on_list=None, new_student=None):
    """Anonymous UCLA chemistry review; times are Los Angeles wall clocks."""
    if not isinstance(when, datetime) or when.tzinfo is not None or when.year != 2026:
        raise ValueError("Supply a local 2026 date and time")
    if any(v is not None and type(v) is not bool for v in (departmental, on_list, new_student)):
        raise ValueError("Use booleans or None")
    rule = rules("ucla.edu")["chemistry"]
    if not any(number in rule[k] for k in ("list_groups", "departmental_majors",
                                           "new_student_period")):
        raise KeyError(number)
    day = when.date().isoformat()
    flags = []
    if number in rule["departmental_majors"] and day <= rule["department_release_day"]:
        if day == rule["department_release_day"]:
            flags.append("check_second_pass_start")
        elif departmental is not True:
            flags.append("department_only" if departmental is False else "verify_department")
    if number in rule["list_groups"]:
        if number in rule["list_extended"]:
            if on_list is not True:
                flags.append("check_two_weeks_after_last_second_pass" if on_list is False
                             else "verify_major_list_and_release")
        elif day <= rule["list_release_day"]:
            if day == rule["list_release_day"]:
                flags.append("check_release_hour")
            elif on_list is not True:
                flags.append("major_list_restricted" if on_list is False else "verify_major_list")
    if number in rule["new_student_period"]:
        if day == rule["new_start_day"]:
            flags.append("check_start_hour")
        elif day > rule["new_start_day"] and when < datetime.fromisoformat(rule["new_end"]):
            if new_student is not True:
                flags.append("new_students_only" if new_student is False else "verify_new_status")
    return {"checks": flags, "source": URL["chem"], "eligibility_verified": None,
            "seat_available": None}


def review_eng(course, *, completed=None, concurrent=(), standing=None,
               remaining_be=None, permission=None, proposal=None):
    """Only explicitly supported Dartmouth undergraduate conditions are checked."""
    if (isinstance(completed, str) or isinstance(concurrent, str)
            or standing not in (None, "engineering_sciences_senior", "be", "other")
            or (remaining_be is not None and (type(remaining_be) is not int or remaining_be < 0))
            or any(b is not None and type(b) is not bool for b in (permission, proposal))):
        raise ValueError("Invalid review attributes")
    rows = [r for r in meetings("dartmouth.edu") if r["course"] == course and r["undergraduate"]]
    if not rows:
        raise KeyError(course)
    ug = rows[0]["undergraduate"]
    cond = rows[0]["extra"] or {}
    flags = []
    prior = set(completed or [])
    together = set(concurrent)
    clauses = cond.get("before", [[x] for x in ug.get("required_all", [])])
    if completed is None and (clauses or cond.get("before_or_with")):
        flags.append("verify_prior_courses")
    elif any(not set(group).intersection(prior) for group in clauses):
        flags.append("missing_prerequisite")
    if completed is not None and not set(cond.get("before_or_with", [])).issubset(prior | together):
        flags.append("missing_prior_or_corequisite")
    if ug["prereq_heading"] and not (ug.get("required_all") or cond):
        flags.append("review_catalog_text")
    if "standing" in cond and standing not in cond["standing"]:
        flags.append("verify_standing" if standing is None else "outside_stated_standing")
    if "remaining_be_range" in cond:
        lo, hi = cond["remaining_be_range"]
        if remaining_be is None:
            flags.append("verify_remaining_courses")
        elif not lo <= remaining_be <= hi:
            flags.append("outside_remaining_range")
    for key, flag in (("permission", permission), ("proposal", proposal)):
        if key in cond and flag is not True:
            flags.append(("verify_" if flag is None else "missing_") + key)
    if "additional" in cond:
        flags.append("check_five_qualifying_courses")
    if "next_consecutive" in cond:
        flags.append("verify_consecutive_term")
    return {"checks": flags, "source": URL["undergraduate"] + "#" + rows[0]["course_link"],
            "conditions": cond, "eligibility_verified": None, "seat_available": None}


def summarize(school):
    rows = list(meetings(school))
    out = {
        "rows": len(rows), "courses": len({r["course"] for r in rows}),
        "timed": sum(bool(r["start"]) for r in rows),
        "named_room": sum(bool(r["room"]) for r in rows),
        "room_capacity": sum(r["room_capacity"] is not None for r in rows),
        "clock_basis": dict(Counter(r["clock_basis"] for r in rows)),
    }
    if school == "ucla.edu":
        return dict(out, ug_catalog_band=sum(bool(r["undergraduate_band"]) for r in rows),
                    possible_components=len(list(component_candidates())))
    return dict(out, ug_catalog=sum(bool(r["undergraduate"]) for r in rows),
                timed_ug_catalog=sum(bool(r["undergraduate"] and r["start"]) for r in rows),
                x_hour=sum(bool(r["x_hour"]) for r in rows),
                cross_listed=sum(bool(r["cross_listed"]) for r in rows))


if __name__ == "__main__":
    print(json.dumps({s: summarize(s) for s in IDS}, indent=2))
