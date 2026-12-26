"""Compare Berkeley Fall 2026 class snapshots to the separate EECS timetable by CCN."""
from __future__ import annotations

from itertools import chain
import re
from time import sleep

from university.policies import berkeley as timetable

from ..common import check, digest, source_record
from . import berkeley_sections as b
from .audit import cli, progress, read

FILE = "berkeley_eecs.json"
CHECKS = {"29603", "34232", "34233", "34845"}
COURSES = tuple("COMPSCI " + code for code in "61A 61B 61C 70 161 162 169A 170 C182 188 189 289A".split()) + (
    "ELENG 66", "ELENG 117B", "EECS 183")
URLS = {c: b.BASE + "content/2026-fall-" + c.lower().replace(" ", "-") + "-001-lec-001" for c in COURSES}
META = {
    "school_id": "berkeley.edu", "term": "Fall 2026", "source": "UC Berkeley Class Search",
    "selection": "Nine historical lecture CCNs in university.policies.berkeley.cases plus CS 61B, 61C, 70, 161, 162 and 170. Each 001 lecture and all entries on its Associated Sections panel.",
    "unit": "Registration rows. Components are nested, not additional persons. Separate course tiers and capacities.",
    "fields": "Current Enrollment statistics and open category labels, course mode indicators, semester dates, associated sections",
    "cautions": "Reported limits and open counts may differ from other captures. 999 series and untimed sections are unresolved. No current availability or permission inferred.",
    "independent_secondary_pages": sorted(CHECKS),
    "missing": ["small-group enrollment behind markers", "actual student overlap across courses", "faculty availability",
                "student academic level and major", "individual schedule", "dates for other secondary sections", "room occupancy"],
}


def lecture(course):
    url = URLS[course]
    row, raw, h = b.main_page(url)
    label = b.clean(h.select_one(".current-enrollment"))
    categories = []
    for tag in h.select(".current-enrollment .details"):
        text = b.clean(tag)
        match = re.fullmatch(r"(-?[\d,]+) (unreserved seats?|reserved for (.+))", text)
        if match:
            name = match[3]
            check(not name or ("@" not in name and "http" not in name), "Unexpected seat category")
            categories.append({"reserved_for": name, "open_count": int(match[1].replace(",", ""))})
    check(bool(categories) == ("Open Reserved Seats:" in label), "Unrecognized seat breakdown " + course)
    # The first number below 'Open Reserved Seats' may be the unreserved category, not the total.
    row.pop("open_reserved")
    row["open_categories"] = categories
    row["no_reserved_label"] = "No Reserved Seats" in label
    row["mode_display"] = row["mode"]
    row["conflict_allowed_indicator"] = "Time Conflict Enrollment Allowed" in row["mode"]
    row["mode"] = row["mode"].split(" Time Conflict Enrollment Allowed")[0]
    return row, source_record(url, raw, row)


def collect():
    f, sources = {}, {}
    for code in COURSES:
        f[code], sources[code] = lecture(code)
        sleep(.85)
        key = code + " panel"
        f[key], sources[key] = b.associated(f[code])
        sleep(.85)
    capture_checks(f, sources)
    return {**META, "sources": sources, "facts": f, "controls": controls(f)}


def capture_checks(f, sources):
    for code, _, child in row_index(f):
        number = child["class_number"]
        if number not in CHECKS:
            continue
        row, raw, _ = b.main_page(child["url"])
        row.pop("open_reserved")
        row["mode_display"] = row["mode"]
        row["mode"] = row["mode"].split(" Time Conflict Enrollment Allowed")[0]
        f[number] = row
        sources[number] = source_record(row["url"], raw, row)
        sleep(.85)

def row_index(f):
    for code in COURSES:
        lecture_id = f[code]["class_number"]
        for row in chain([f[code]], f[code + " panel"]):
            yield code, lecture_id, row


def reference():
    return {r["ccn"]: r for r in timetable.sections() if r["course"] in COURSES}


def slot(item):
    def clock(t):
        return None if t is None else f"{t//60:02}:{t%60:02}"
    return {"days": item["days"], "start": clock(item["start"]), "end": clock(item["end"]), "room": item["room"]}


def difference(row, reference_row):
    if reference_row is None:
        return ["not_in_frozen_timetable_subset"]
    edits = [k for k, k2 in (("section", "section"), ("kind", "component"), ("course", "course"))
             if row[k] != reference_row[k2]]
    if [slot(s) for s in row["meetings"]] != reference_row["meetings"]:
        edits.append("days_clock_or_room")
    return edits


def controls(f):
    frozen = reference()
    used, differences, reservation_delta, indexed = set(), {}, {}, {}
    totals, tiers = {}, {}
    for code, parent_id, row in row_index(f):
        ccn = row["class_number"]
        check(ccn not in used and row["term"] == META["term"] and row["course"] == code, "CCN scope " + ccn)
        used.add(ccn)
        b.validate_row(row)
        if ccn in CHECKS:
            item = f[ccn]
            b.validate_row(item)
            b.crosscheck(item, row)
            check(item["url"] == row["url"], "Child URL")
        reference_row = frozen.get(ccn)
        edits = difference(row, reference_row)
        if edits:
            differences[ccn] = edits
        if ccn == parent_id:
            check(row["kind"] == "LEC" and row["section"] == "001" and row["url"] == URLS[code], "Lecture " + code)
            check(reference_row and not any(k in edits for k in ("course", "kind", "section")), "Lecture CCN")
            previous = reference_row["case"]
            if previous:
                indexed[ccn] = {"indexed_limit": previous["section_max"], "new_limit": row["limit"],
                                "indexed_waitlist_max": previous["waitlist_max"], "new_waitlist_max": row["waitlist_limit"],
                                "prior_source": previous["source"]}
            if row["open_categories"]:
                reservation_delta[ccn] = sum(c["open_count"] for c in row["open_categories"]) - row["open"]
            tier = reference_row["band"]
            tier_count = tiers.setdefault(tier, {"lectures": 0, "enrolled": 0, "limit": 0})
            tier_count["lectures"] += 1
            tier_count["enrolled"] += row["enrolled"]
            tier_count["limit"] += row["limit"]
    for code in COURSES:
        groups = {}
        components = f[code + " panel"]
        for kind in sorted({r["kind"] for r in components}):
            subset = [r for r in components if r["kind"] == kind]
            report = b.margins(f[code], subset)
            for label, part in (("review_999", [r for r in subset if r["section"].startswith("999")]),
                                ("other", [r for r in subset if not r["section"].startswith("999")])):
                report[label] = {"n": len(part), "enrolled": sum(r["enrolled"] for r in part),
                                 "limit": sum(r["limit"] for r in part)}
            groups[kind] = report
        totals[code] = groups
    return {"course_tiers_lecture_totals": tiers, "indexed_limits": indexed, "class_numbers": len(used),
            "frozen_timetable_selected": len(frozen), "only_frozen": sorted(set(frozen) - used),
            "only_new": sorted(used - set(frozen)), "changed_registration_or_clock_fields": differences,
            "open_categories_minus_total_open": reservation_delta, "component_reconciliation": totals,
            "student_pairs": None}


def validate(d):
    f, sources = d["facts"], d["sources"]
    check(all(d[k] == v for k, v in META.items()) and set(sources) == set(f) ==
          {c + part for c in COURSES for part in ("", " panel")} | CHECKS, "EECS scope")
    for key in CHECKS:
        check(sources[key]["url"] == f[key]["url"] and sources[key]["selected_sha256"] == digest(f[key]), "Child " + key)
    for code, url in URLS.items():
        for key, target in [(code, url), (code + " panel", f[code]["associated_url"])]:
            check(sources[key]["url"] == target and sources[key]["selected_sha256"] == digest(f[key]), "Source " + key)
    stats = controls(f)
    check(stats == d["controls"], "Catalog or snapshot changed")
    return [{"term": d["term"], "lectures": len(COURSES), "class_numbers": stats["class_numbers"],
             "prior_index_cases": len(stats["indexed_limits"]), "catalog_bands": stats["course_tiers_lecture_totals"],
             "actual_student_pairs": None}]

def class_rows():
    """Join by CCN only. Match status, enrollment and classroom availability are separate concepts."""
    d = read(FILE)
    validate(d)
    f, frozen = d["facts"], reference()
    for code, parent_id, row in row_index(f):
        ccn = row["class_number"]
        if ccn in CHECKS:
            row = f[ccn]
        old = frozen.get(ccn)
        state = "reported_clock"
        if row["section"].startswith("999"):
            state = "review_999"
        elif not row["meetings"] or not all(m["days"] and m["start"] is not None and m["end"] is not None
                                             for m in row["meetings"]):
            state = "clock_unknown"
        yield {**row, "school_id": d["school_id"], "lecture_number": parent_id,
               "timetable_band": old["band"] if old else None, "review": state,
               "source": row["url"] if ccn == parent_id or ccn in CHECKS else f[code]["associated_url"],
               "usable_clock": row["meetings"] if state == "reported_clock" else None,
               "prior_index": d["controls"]["indexed_limits"].get(ccn),
               "timetable_differences": difference(row, old), "effective_capacity": None,
               "actual_student_assignments": None}


def progress_rows():
    d = read(FILE)
    yield from progress(d, validate(d), "berkeley_eecs_lecture_and_associated_snapshot", FILE,
                        "mixed_catalog_tiers_999_markers_no_assignment_joins_or_live_capacity")


if __name__ == "__main__":
    cli(FILE, validate, collect)
