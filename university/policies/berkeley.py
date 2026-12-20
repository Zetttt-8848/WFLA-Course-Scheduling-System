"""Berkeley EECS schedules, rooms and undergraduate registration checks.

The printed clock is preserved. Neither a catalog band nor a published limit
constitutes admission, proof of attendance or a current seat count.
"""
from __future__ import annotations

from collections import Counter, defaultdict
import json
from pathlib import Path
import re

from . import _clock, _days, _range, load_profiles, teaching_dates
from .berkeley_extract import SCHEDULE
from .berkeley_rooms import PATHS, SITE


DATA = Path(__file__).with_name("berkeley-fall")
SCHOOL = "berkeley.edu"
TERM = "2026-fall"
PROGRAMS = {"EECS", "ECE", "EECS_joint", "CS", "other_coe", "engineering_undeclared",
            "lns_undeclared", "other_major", "data_science", "visiting"}
PHASES = {"phase1", "phase2", "adjustment", "post_adjustment"}
GRADES = "F D- D D+ C- C C+ B- B B+ A- A A+".split()


def _file(name):
    result = json.loads((DATA / (name + ".json")).read_text("utf8"))
    if result["school_id"] != SCHOOL or result["term"] != TERM:
        raise ValueError("Unexpected school or term")
    return result


def cases():
    """Dated lecture-level evidence from the earlier Class Search index."""
    rows = _file("cases")["records"]
    if len({c["ccn"] for c in rows}) != len(rows):
        raise ValueError("Duplicate lecture CCN")
    for c in rows:
        if not c["source"].startswith("https://classes.berkeley.edu/"):
            raise ValueError("Expected Class Search evidence")
        _range(c["first"], c["last"])
        _clock(c["start"], c["end"])
        _days(c["days"])
        yield c


def policy():
    return _file("policy")


def _number_band(course, rules):
    # Only the catalog key is applied. Never infer students' class years.
    token = course.split()[1]
    m = re.fullmatch(r"C?(\d+)[A-Z]*", token)
    if not m:
        return None
    return next((v for low, high, v in rules["catalog_number_bands"]
                 if low <= int(m[1]) <= high), None)


def _room_number(label):
    hits = re.findall(r"(?<!\w)(?:[A-Z]{0,2}\d+[A-Z]{0,2})(?!\w)", label)
    if len(hits) != 1:
        return None
    code = hits[0]
    return str(int(code)) if code.isdigit() else code


def inventory():
    """Physical room evidence. Missing equipment tags are unknown."""
    data = _file("odac")
    for building in data["buildings"]:
        key = building["building"]
        if building["source"] != SITE + PATHS[key]:
            raise ValueError("Unknown ODAC source")
        for row in building["rooms"]:
            code = _room_number(row["label"])
            inconsistent = (row["standard"] is not None and row["maximum"] is not None
                            and row["standard"] > row["maximum"])
            yield dict(row, room=(key + " " + code) if code else None,
                       standard_above_maximum=inconsistent,
                       capacity_source="odac", school_id=SCHOOL,
                       building_source=building["source"], available=None)
    info = policy()
    yield {"room": "Cory 521", "label": "Cory 521", "tags": [],
           "capacity_source": "bcal", "bcal": info["cory521_bcal_capacity"],
           "maximum": None, "standard": None, "available": None, "standard_above_maximum": None,
           "url": info["sources"]["cory"]["url"], "school_id": SCHOOL}


def sections():
    """One record per CCN including missing-time and 999-series records."""
    seen = set()
    rules = policy()
    from_search = {row["ccn"]: row for row in cases()}
    for key, url in SCHEDULE.items():
        data = _file(key)
        if data["source"] != url:
            raise ValueError("Mismatched schedule")
        for r in data["records"]:
            ccn = r["ccn"]
            if ccn in seen:
                raise ValueError("Duplicate timetable CCN")
            seen.add(ccn)
            listed = from_search.pop(ccn, None)
            if listed is not None:
                slot = {k: listed[k] for k in ("days", "start", "end", "room")}
                if (listed["course"] != r["course"] or listed["type"] != r["component"]
                        or listed["section"] != r["section"] or [slot] != r["meetings"]):
                    raise ValueError("Search and schedule facts disagree; review term versions")
            for m in r["meetings"]:
                _days(m["days"])
                _clock(m["start"], m["end"])
            if r["section"].startswith("999"):
                state = "review_999"
            elif r["meetings"]:
                state = "timed"
            else:
                state = "unresolved"
            detail = listed or {}
            yield dict(r, school_id=SCHOOL, term=TERM, source=url, retrieved=data["retrieved"],
                       version=rules["version"], band=_number_band(r["course"], rules),
                       state=state, case=listed, section_max=detail.get("section_max"),
                       first=detail.get("first"), last=detail.get("last"),
                       seat_available=None, eligibility_verified=None)
    if from_search:
        raise ValueError("Class Search CCN missing from timetable")


def meetings():
    """One row per time interval. Unknowns give one row with no usable clock.

    Candidate dates require section date evidence intersected with the regular
    instructional calendar. These are not observed or guaranteed class dates.
    """
    room_index = defaultdict(list)
    for room in inventory():
        if room["room"]:
            room_index[room["room"]].append(room)
    profile = load_profiles()[SCHOOL]
    cal = profile["calendar"]
    for s in sections():
        raw = s.pop("meetings")
        slots = raw if s["state"] == "timed" else []
        for n, item in enumerate(slots or [{}], 1):
            room = item.get("room")
            room = None if room == "Off Campus" else room
            dates = None
            if item and s["case"]:
                start, stop = max(s["first"], cal["first"]), min(s["last"], cal["last"])
                dates = teaching_dates(profile, item["days"], start, stop,
                                       start=item["start"], end=item["end"])
            yield dict(s, days=item.get("days"), start=item.get("start"), end=item.get("end"),
                       room=room, room_evidence=room_index.get(room, []), occurrence=n,
                       regular_dates=dates, reported=raw[n-1] if raw else None)


def _program_checks(course, band, program, phase, terms, rules, case):
    if phase == "post_adjustment":
        return ["college_late_change_review"]
    if band == "graduate":
        graduate_pair = course.startswith("COMPSCI ") and any(
            course == "COMPSCI " + grad for _, grad in rules["cs_mezzanine"])
        if graduate_pair:
            return ["ug_version_only"]
        return (["graduate_permission_and_mezzanine_review"] if phase == "adjustment"
                else ["ug_blocked_graduate_course"])
    if course.startswith("COMPSCI "):
        family = rules["cs_ug_named"].get(course)
        if family == "open":
            return ["check_open_seats"]
        if family == "bridge":
            return ["partial_credit_bridge_advising"]
        if family == "reserved":
            return ["reservation_or_waitlist" if phase != "adjustment"
                    else "check_waitlist_position_and_unreserved_seats"]
        if family == "open_upper":
            return ["check_reserved_group_and_first_class_day"]
        if family == "phase_specific":
            if program in rules["cs_direct_declared"] or program == "engineering_undeclared":
                return ["check_reservations"]
            if program == "lns_undeclared":
                if terms is None:
                    return ["verify_terms_in_attendance"]
                if terms in rules["cs_70_undeclared_terms"]:
                    return ["check_reservations"]
            return ["check_waitlist_position" if phase == "adjustment" else "waitlist_only"]
        if family == "program_specific" or band == "upper":
            if program in rules["cs_direct_declared"]:
                return ["check_reservations"]
            if program == "engineering_undeclared":
                return ["verify_undeclared_engineering_status"]
            if program == "data_science" and band == "upper":
                return ["verify_negotiated_data_science_seats"]
            return ["program_block_enroll_and_waitlist"]
    elif course in rules["ee_ug_prereqs"] or band == "upper":
        if program == "visiting":
            return ["program_block_enroll_and_waitlist"]
        if course in rules["ee_ug_prereqs"]:
            return ["reservation_or_waitlist"]
        if case.get("phase12") and phase != "adjustment" and program not in case["phase12"]:
            return ["verify_section_phase_restrictions"]
        if program in rules["ee_direct_declared"]:
            return ["check_reservations"]
        if course.replace("EECS C", "EECS ") in rules["ee_exception_labels"] and " C" in course:
            return ["verify_shared_course_label"]
        if program == "engineering_undeclared":
            return ["verify_undeclared_engineering_status"]
        if course in rules["ee_exception_labels"] and program != "other_coe":
            return ["outside_ee_waitlist_guideline"]
        if phase == "adjustment":
            return ["verify_reservation_expiry"]
        if program == "other_coe" and course not in rules["ee_exception_labels"]:
            return ["reservation_or_waitlist"]
        return ["waitlist_only"]
    return ["no_program_rule"]


def review(ccn, *, program, phase, terms=None, completed=None, grades=None):
    """Run a limited undergraduate scenario with anonymous program attributes.

    "completed" is a list of exact course labels. When supplied, "grades"
    maps a subset to passing or failing US letter grades. Equivalence and
    transfer credit must be reviewed separately. No individual data are used.
    """
    if program not in PROGRAMS or phase not in PHASES:
        raise ValueError("Unknown program group or enrollment phase")
    if terms is not None and (type(terms) is not int or terms < 1):
        raise ValueError("Use the school's positive terms-in-attendance count")
    if (isinstance(completed, str) or (grades is not None and (
            not isinstance(grades, dict) or not set(grades) <= set(completed or [])
            or any(g not in GRADES for g in grades.values())))):
        raise ValueError("Supply course labels and a corresponding grade mapping")
    r = next((row for row in sections() if row["ccn"] == ccn), None)
    if r is None:
        raise KeyError(ccn)
    course, case = r["course"], r["case"] or {}
    rules = policy()
    flags = _program_checks(course, r["band"], program, phase, terms, rules, case)
    required = case.get("required_any") or rules["ee_ug_prereqs"].get(course)
    if required:
        matches = set(required).intersection(completed or [])
        if completed is None:
            flags.append("verify_prerequisite")
        elif not matches:
            flags.append("missing_listed_prerequisite")
        elif case.get("min_grade"):
            grade_index = GRADES.index(case["min_grade"])
            available = {k: g for k, g in (grades or {}).items() if k in matches}
            if not any(GRADES.index(g) >= grade_index for g in available.values()):
                flags.append("verify_grade" if len(matches) > len(available)
                             else "below_stated_grade")
    else:
        flags.append("other_prerequisites_unverified")
    if set(completed or []).intersection(case.get("no_credit_after", [])):
        flags.append("credit_exclusion")
    if case.get("placeholders"):
        flags.append("select_placeholders_then_verify_staff_assignment")
    if r["state"] != "timed":
        flags.append("no_usable_clock")
    if r["section_max"] == 0:
        flags.append("indexed_limit_zero")
    source = rules["sources"]["cs" if course.startswith("COMPSCI ") else "ee"]
    return {"section": r, "checks": flags, "required_any": required,
            "source": source, "seat_available": None, "eligibility_verified": None}


def review_spaces():
    """Find limit discrepancies and identical weekly tuples; never deduplicate by time."""
    groups = defaultdict(list)
    ceiling_checks = []
    for m in meetings():
        if m["room"] and m["start"]:
            groups[(m["room"], m["days"], m["start"], m["end"])].append(m)
        if m["section_max"] is not None:
            for src in m["room_evidence"]:
                if src["maximum"] is not None and m["section_max"] > src["maximum"]:
                    ceiling_checks.append({"room": m["room"], "ccn": m["ccn"],
                                           "room_max": src["maximum"],
                                           "indexed_limit": m["section_max"],
                                           "room_source": src["url"],
                                           "section_source": m["case"]["source"]})
    pairs = [{"COMPSCI " + x for x in pair} for pair in policy()["cs_mezzanine"]]
    shared = []
    for (room, days, start, end), rows in groups.items():
        ids = sorted({r["ccn"] for r in rows})
        if len(ids) < 2:
            continue
        courses = {r["course"] for r in rows}
        shared.append({"room": room, "days": days, "start": start, "end": end, "ccns": ids,
                       "courses": sorted(courses), "cs_mezzanine_pair": courses in pairs,
                       "verified_joint_session": None})
    return {"same_weekly_tuple": shared, "indexed_limit_above_maximum": ceiling_checks,
            "standard_above_maximum": [r for r in inventory() if r["standard_above_maximum"]]}


def summarize():
    entries = list(sections())
    slots = list(meetings())
    timed = [m for m in slots if m["start"]]
    rooms = list(inventory())
    by_space = defaultdict(set)
    for m in timed:
        if m["room"]:
            by_space[(m["room"], m["days"], m["start"], m["end"])].add(m["ccn"])
    return {
        "ccns": len(entries),
        "courses": len({r["course"] for r in entries}),
        "catalog_bands_by_ccn": dict(Counter(r["band"] for r in entries)),
        "states": dict(Counter(r["state"] for r in entries)),
        "quarantined_999_clocks": sum(r["state"] == "review_999" and bool(r["meetings"])
                                       for r in entries),
        "usable_intervals": len(timed),
        "named_room_intervals": sum(m["room"] is not None for m in timed),
        "room_references": len(rooms),
        "with_room_reference": sum(bool(m["room_evidence"]) for m in timed),
        "with_odac_maximum": sum(any(ref["maximum"] is not None for ref in m["room_evidence"])
                                 for m in timed),
        "identical_slot_room_sets": sum(len(ids) > 1 for ids in by_space.values()),
        "matched_class_search": sum(r["case"] is not None for r in entries),
        "regular_candidate_dates": sum(len(m["regular_dates"] or []) for m in timed),
    }


if __name__ == "__main__":
    print(json.dumps(summarize(), ensure_ascii=False, indent=2))
