"""Berkeley Fall 2026 introductory physics. Published registration margins and conditional pairings."""
from __future__ import annotations

from itertools import combinations
from datetime import date
import re
from time import sleep

from . import berkeley_sections as b
from .audit import cli, progress, read
from ..common import check, digest, source_record

FILE = "berkeley_physics.json"
URLS = {code + "-" + sec: b.BASE + "content/2026-fall-physics-" + code.lower() + "-" + sec + "-lec-" + sec
        for code in ("7A", "7B", "8A", "8B") for sec in ("001", "002")}
META = {
    "school_id": "berkeley.edu", "term": "Fall 2026", "source": "UC Berkeley Class Search",
    "selection": "PHYSICS 7A, 7B, 8A, 8B lecture 001 and 002, their Associated Sections panels and individual section pages",
    "fields": "Enrollment counts, meetings, notes and workload. Class numbers are public identifiers, not people.",
    "unit": "One enrollment at lecture level, also represented separately as one LAB and one DIS. Never sum across levels.",
    "linkage": "Lab is the entry component. Class notes describe a forced matching rule with 104A to 104B and lecture 1 as the example.",
    "inference": "Same three digits plus A/B applied outside the example is an extrapolation checked against each margin and clock. No student-level matches.",
    "scope": "Page values after term, no census date. No complete list of offerings or current eligibility claimed.",
    "missing": ["student identities", "undergraduate status", "other courses taken", "major and year distribution",
                "live and physical capacity", "instructor availability", "individual exceptions", "exam attendance"],
}


def policy(key, h):
    text = b.clean(h.select_one("#section-class-notes"))
    for phrase in ("Switching sections is not allowed", "must attend your D/L sections during the first and second week",
                   "The LAB is the enrollment section", "automatically enrolled in the corresponding DIS & LEC",
                   "mismatched lab/discussion", "Lab 104A, the system will add Discussion 104B and lecture 1 automatically",
                   "if you try to enroll in multiple sections", "you may not attend your DIS/LAB sections"):
        check(phrase in text, "Class notes " + key + " " + phrase)
    slots = re.findall(r"MT([12]) (?:on )?(\d{1,2})/(\d{1,2})/26[^;]*?from ([78])-([0-9]+) PM",
                       text.split("show more ")[-1])
    check([s[0] for s in slots] == ["1", "2"] and
          all(int(t) - int(s) == 2 for _, m, d, s, t in slots), "Midterms " + key)
    windows = [[date(2026, int(m), int(d)).isoformat(), (12+int(s))*60, (12+int(t))*60] for _, m,d,s,t in slots]
    load = next(b.clean(s) for s in h.select("section.collapsable") if b.clean(s.select_one("h3")) == "Hours & Workload")
    hours = {}
    for label in ("discussion", "laboratory", "lecture", "outside work"):
        match = re.search(r"(\d+) hours of " + label, load)
        check(match, "Workload " + key)
        hours[label] = int(match[1])
    return {"enter_via": "LAB", "auto": ["DIS", "LEC"], "number_example": ["104A", "104B", "001"],
            "switching_allowed": False, "attendance_to_avoid_drop_weeks": [1, 2], "waitlist_counts_as_enrolled": False,
            "midterm_windows": windows, "tentative_midterms": "tentatively scheduled" in text,
            "hours_per_week": hours, "no_reserved_seats_shown": "No Reserved Seats" in b.clean(h.select_one(".current-enrollment"))}


def collect():
    """Serial reads of public class pages. Allow time between requests, no student or faculty names retained."""
    facts, sources = {}, {}
    for key, url in URLS.items():
        parent, raw, h = b.main_page(url)
        facts[key] = {"class": parent, "rules": policy(key, h)}
        sources[key] = source_record(url, raw, facts[key])
        sleep(.9)
        panel = key + " panel"
        facts[panel], sources[panel] = b.associated(parent)
        sleep(.9)
    for key in URLS:
        for linked in facts[key + " panel"]:
            url, ccn = linked["url"], linked["class_number"]
            page, raw, _ = b.main_page(url)
            b.crosscheck(page, linked)
            facts[ccn] = page
            sources[ccn] = source_record(url, raw, page)
            sleep(.9)
    return {**META, "facts": facts, "sources": sources, "controls": controls(facts)}

def pairs(f, key):
    parent = f[key]["class"]
    classes = [f[r["class_number"]] for r in f[key + " panel"]]
    groups = {}
    for item in classes:
        m = re.fullmatch(r"(\d{3})([AB])", item["section"])
        check(m and m[1][0] == str(int(parent["section"])) and item["kind"] == {"A": "LAB", "B": "DIS"}[m[2]],
              "Unexpected component pattern")
        slot = groups.setdefault(m[1], {})
        check(m[2] not in slot, "Duplicate lab or discussion")
        slot[m[2]] = item
    for n in sorted(groups):
        check(set(groups[n]) == {"A", "B"}, "Unpaired section")
        yield parent, groups[n]["A"], groups[n]["B"]


def clashes(row1, row2):
    for m in row1["meetings"]:
        for n in row2["meetings"]:
            if (max(m["first"], n["first"]) <= min(m["last"], n["last"]) and
                    set(m["days"]) & set(n["days"]) and
                    max(m["start"], n["start"]) < min(m["end"], n["end"])):
                yield m, n


def controls(f):
    seen, totals, room_gaps, windows, rooms = {}, {}, [], set(), {}
    examples = examples_enrolled = count = registrations = 0
    for key in URLS:
        parent = f[key]["class"]
        rows = f[key + " panel"]
        mid1, mid2 = f[key]["rules"]["midterm_windows"]
        check("2026-08-26" <= mid1[0] < mid2[0] <= "2026-12-11" and
              all(0 <= start < end <= 1440 and end - start == 120 for _, start, end in (mid1, mid2)),
              "Midterm order or duration")
        course, section = key.split("-")
        check(parent["kind"] == "LEC" and parent["section"] == section and parent["course"] == "PHYSICS " + course
              and parent["units"] == 4 and parent["url"] == URLS[key], "Scope " + key)
        for row in [parent, *rows]:
            item = row if row is parent else f[row["class_number"]]
            b.crosscheck(item, row)
            check(item["term"] == META["term"] and item["course"] == parent["course"]
                  and item["url"] == row["url"] and item["class_number"] not in seen, "Identity " + key)
            seen[item["class_number"]] = item
            check(item["meetings"] and all(m["first"] and m["last"] and m["days"] and m["start"] is not None
                                           and m["end"] is not None for m in item["meetings"]), "Missing clock")
            for m in item["meetings"]:
                windows.add((m["first"], m["last"]))
                if not m["room"]:
                    room_gaps.append(item["class_number"])
                else:
                    rooms.setdefault(m["room"], set()).add(item["class_number"])
        totals[key] = {}
        for kind in ("LAB", "DIS"):
            bucket = [r for r in rows if r["kind"] == kind]
            report = b.margins(parent, bucket)
            check(bucket and not report["open_minus_limit_less_enrolled"] and
                  not report["child_sum_minus_parent"]["enrolled"], "Enrollment totals")
            totals[key][kind] = report
        for lec, lab, dis in pairs(f, key):
            check(lab["enrolled"] == dis["enrolled"] and lab["limit"] == dis["limit"], "Pair totals")
            check(all(not list(clashes(a, b_)) for a, b_ in combinations((lec, lab, dis), 2)), "Pair clocks")
            if lab["section"] == "104A":
                examples += 1
                examples_enrolled += lab["enrolled"]
            count += 1
            registrations += lab["enrolled"]
    collisions = []
    for room in sorted(rooms):
        for one, two in combinations(sorted(rooms[room]), 2):
            if any(a["room"] == c["room"] == room for a, c in clashes(seen[one], seen[two])):
                collisions.append([one, two, room])
    return {"by_lecture": totals, "course_registrations": registrations, "n_classes": len(seen),
            "pairings": count, "example_104a": examples, "example_lab_enrollments": examples_enrolled,
            "date_ranges": [list(k) for k in sorted(windows)], "without_room": sorted(set(room_gaps)),
            "same_displayed_room_and_clock": collisions, "cross_course_intersections": None}


def validate(d):
    check(all(d[k] == v for k, v in META.items()), "Source scope")
    f, sources = d["facts"], d["sources"]
    addresses = URLS.copy()
    for key in URLS:
        panel = key + " panel"
        addresses[panel] = f[key]["class"]["associated_url"]
        for row in f[panel]:
            addresses[row["class_number"]] = row["url"]
    check(set(f) == set(sources) == set(addresses), "Unexpected tables")
    for name, url in addresses.items():
        check(sources[name]["url"] == url and sources[name]["selected_sha256"] == digest(f[name]), "Source " + name)
    c = controls(f)
    check(c == d["controls"], "Unreconciled physics classes")
    return [{"term": d["term"], "lectures": len(URLS), "class_numbers": c["n_classes"],
             "sections_without_room": len(c["without_room"]), "candidate_lab_discussion_pairs": c["pairings"],
             "course_registrations": c["course_registrations"], "actual_multicourse_intersection": None}]

def class_rows():
    """One row per class number. Do not sum lecture, lab and discussion margins as separate people."""
    d = read(FILE)
    validate(d)
    f = d["facts"]
    for key in URLS:
        parent = f[key]["class"]
        for row in [parent] + [f[r["class_number"]] for r in f[key + " panel"]]:
            yield {**row, "school_id": META["school_id"], "lecture_number": parent["class_number"],
                   "course_units": parent["units"], "effective_capacity": None}


def conditional_bundles():
    """One grouped demand candidate per lab, checking enrollment marginals without imputing individuals."""
    d = read(FILE)
    validate(d)
    f = d["facts"]
    for key in URLS:
        for lec, lab, dis in pairs(f, key):
            yield {"school_id": d["school_id"], "term": d["term"], "course": lec["course"],
                   "evidence_type": "public_simulation", "lecture": lec["class_number"],
                   "lab": lab["class_number"], "discussion": dis["class_number"],
                   "entry": lab["class_number"], "observed_lab_registrations": lab["enrolled"],
                   "units_once": lec["units"], "source": lec["url"], "assignment_witness": None,
                   "mapping_basis": "explicit_example" if lab["section"] == "104A" else "same_digits_extrapolation"}


def progress_rows():
    d = read(FILE)
    yield from progress(d, validate(d), "berkeley_fall_physics_registered_margins", FILE,
                        "public_component_margins_only_no_individual_requests_or_cross_course_intersection")


if __name__ == "__main__":
    cli(FILE, validate, collect)
