"""Brown CS teaching assignments and conditional lab demand, Fall 2026."""
from __future__ import annotations

import re
import time

from university.policies import brown
from ..common import check, digest, get, source_record
from .audit import cli, progress, read

FILE = "brown_labs.json"
REG, EXT = "CSCI0111", "CSCI0111-E"
URLS = {
    "program": "https://cs.brown.edu/courses/ta/",
    "job": "https://cs.brown.edu/degrees/undergrad/jobs/uta/",
    REG: "https://cs111-docs.cs.brown.edu/s/syllabus-f26",
    EXT: "https://cs.brown.edu/courses/csci0111e/fall26/resources/syllabus.html",
}
TERM = "2026-fall"


def extract(key, raw):
    from bs4 import BeautifulSoup

    page = BeautifulSoup(raw, "html.parser")
    text = " ".join((page.select_one("main") or page.body).get_text(" ").replace("**", "").split())
    if key == "program":
        hit = re.search(r"employs more than (\d+) undergraduates each semester", text)
        check(hit, "No per-semester department observation")
        return {"scope": "CS undergraduate employment", "term": None,
                "relation": "strictly_more_than", "people": int(hit[1])}
    if key == "job":
        hit = re.search(r"no more than (\d+) hours per week of work across the semester", text)
        check(hit and "weekly lab, discussion, or other small-group sections" in text, "UTA duties")
        return {"scope": "CS UTA duties", "term": None,
                "may_run_labs": True, "weekly_hours_upper": int(hit[1])}
    title = " ".join(page.title.get_text(" ").split())
    if key == REG:
        check("CSCI 0111 (Computing Foundations: Data): Syllabus, Fall 2026" in text
              and "no longer have an asynchronous S02" in text, "Course identity")
        check("temporary lab-switch request form" in text and "miss two labs" in text,
              "0111 attendance or switch")
        absences, request = 2, "temporary_form"
    else:
        check(key == EXT and "CSCI 0111E" in title and "Thurs Sept 10th" in text
              and "Mon / Wed / Fri" in text, "Course identity")
        check("miss one lab" in text and "by Tuesday night" in text and
              "lottery for seats" in text, "0111E attendance, invitation or switch")
        absences, request = 1, "by_tuesday_night"
    lab = re.search(r"(\d+)-hour in-person lab section once per week "
                    r"\((\d+)-(\d+) students and (\d+) TAs\)", text)
    outside = re.search(r"(\d+)-(\d+) hours a week outside of class", text)
    check(lab and outside and "run labs, hold office hours" in text, "Lab and staff roles")
    check("3 hours a week in lecture" in text and "2 hours a week in lab" in text, "Workload")
    check("within 20 minutes of the start time" in text and
          "the TAs may refuse to accommodate you" in text, "Temporary spaces")
    return {"term": TERM, "course": key, "lab_minutes": int(lab[1]) * 60,
            "typical_size": [int(lab[2]), int(lab[3])], "tas_per_lab": int(lab[4]),
            "in_person": True, "weekly_sessions_per_student": 1,
            "attendance_window_minutes": 20, "switch_request": request,
            "refusal_if_no_temporary_spaces": True, "free_absences": absences,
            "study_hours_per_week": {"lecture": 3, "lab": 2, "outside": list(map(int, outside.groups()))},
            "actual_attendance": None, "lab_clock": None, "uta_count": None}

def joined():
    """Key to frozen Fall 2026 seats. A dated pair of weekdays is not two sections."""
    joined_rows = {}
    for row in brown.meetings():
        key = row["course"]
        if key not in (REG, EXT):
            continue
        check(row["term"] == TERM and row["level_band"] == "undergraduate"
              and row["rule"]["source"] == URLS[key] and key not in joined_rows, "Timetable linkage")
        lab = row["rule"]["lab"]
        joined_rows[key] = {
            **{k: row[k] for k in ("crn", "section_max", "days", "start", "end", "source", "retrieved")},
            "size_range": lab["size_range"], "minutes": lab["minutes"], "weekly": lab["weekly"],
            "dates": brown.metadata()[0]["cs0111e"]["labs"] if key == EXT else None,
        }
    return joined_rows


def collect():
    facts, sources = {}, {}
    for key, url in URLS.items():
        if sources:
            time.sleep(1.5)
        raw = get(url)
        facts[key] = extract(key, raw)
        sources[key] = source_record(url, raw, facts[key])
    return {"school_id": "brown.edu", "term": TERM, "facts": facts,
            "sources": sources, "published_lectures": joined()}


def validate(d):
    check((d["school_id"], d["term"]) == ("brown.edu", TERM), "Term")
    facts = d["facts"]
    check(set(facts) == set(d["sources"]) == set(URLS), "Source set")
    for key, url in URLS.items():
        src = d["sources"][key]
        check(src["url"] == url and src["selected_sha256"] == digest(facts[key]), key)
    check(facts["program"] == {"scope": "CS undergraduate employment", "term": None,
                               "relation": "strictly_more_than", "people": 400}, "Department scope")
    check(facts["job"] == {"scope": "CS UTA duties", "term": None,
                           "may_run_labs": True, "weekly_hours_upper": 10}, "Role scope")
    check(d["published_lectures"] == joined(), "Changed frozen class match")
    stats = [{"term": "CS undergraduate TA program (undated)",
              "per_term_people_strictly_more_than": 400, "per_uta_weekly_hours_upper": 10}]
    for key, crn, cap, free in ((REG, "13666", 50, 2), (EXT, "16127", 40, 1)):
        row = facts[key]
        lec = d["published_lectures"][key]
        check((row["course"], row["term"], lec["crn"], lec["section_max"]) == (key, TERM, crn, cap), key)
        check(lec["days"] == "MWF" and (lec["start"], lec["end"]) == ("10:00", "10:50"), "Clock")
        check(row["lab_minutes"] == lec["minutes"] == 120 and row["typical_size"] == lec["size_range"] == [18, 24]
              and row["tas_per_lab"] == 2 and row["weekly_sessions_per_student"] == lec["weekly"] == 1, key)
        check(row["in_person"] is True and row["attendance_window_minutes"] == 20 and row["free_absences"] == free
              and row["refusal_if_no_temporary_spaces"] is True and
              row["switch_request"] == ("temporary_form" if key == REG else "by_tuesday_night"), key)
        check(row["study_hours_per_week"] == {"lecture": 3, "lab": 2, "outside": [7, 12]}, key)
        check(all(row[k] is None for k in ("actual_attendance", "lab_clock", "uta_count")), "Unknown fields")
        stats.append({"term": "Fall 2026 " + key, "ta_roles_per_lab": row["tas_per_lab"],
                      "ta_contact_minutes_per_lab": row["lab_minutes"] * row["tas_per_lab"],
                      "published_lecture_limit": cap, "lab_absence_allowance": free})
    return stats


def rows():
    d = read(FILE)
    validate(d)
    return [{**d["facts"][key], "syllabus": URLS[key], "lecture": d["published_lectures"][key]}
            for key in (REG, EXT)]

def _lab_week(n, size_min, size_max, minutes, roles, weekly_minutes, other_minutes):
    check(type(n) is int and n >= 0, "Students must be a nonnegative integer")
    check(type(other_minutes) is int and 0 <= other_minutes <= weekly_minutes, "Other weekly tasks")
    # Screening a full assumed roster. Endpoints are descriptive in the actual syllabi.
    groups = (n + size_max - 1) // size_max
    max_groups_if_strict = n // size_min
    shifts = groups * roles
    q = (weekly_minutes - other_minutes) // minutes
    people = 0 if groups == 0 else max(roles, (shifts + q - 1) // q) if q else None
    return {"students_assumed": n,
            "min_groups_if_size_ceiling": groups,
            "groups_if_both_endpoints_hard": ([groups, max_groups_if_strict]
                                              if groups <= max_groups_if_strict else None),
            "students_above_prior_whole_groups": n % size_max,
            "short_of_min_size_at_required_groups": max(groups * size_min - n, 0),
            "ta_lab_assignments": shifts, "ta_contact_minutes": shifts * minutes,
            "assumed_nonlab_minutes_per_uta": other_minutes,
            "weekly_groups_per_uta_upper": q,
            "min_utas_if_free_times_and_all_roles_uta": people}


def scenario(regular_students, extended_students, *, other_minutes=0):
    """Conditional stress case. Keep the two CRNs separate, with no staff overlap by assumption."""
    d = read(FILE)
    validate(d)
    facts = d["facts"]
    out = {}
    for key, students in ((REG, regular_students), (EXT, extended_students)):
        f = facts[key]
        lec = d["published_lectures"][key]
        s = _lab_week(students, *f["typical_size"], f["lab_minutes"], f["tas_per_lab"],
                      60 * facts["job"]["weekly_hours_upper"], other_minutes)
        s.update(crn=lec["crn"], students_above_displayed_max=max(0, students - lec["section_max"]))
        if lec["dates"]:
            weeks = len(lec["dates"]["dates"])
            s.update(weeks_in_lab_calendar=weeks,
                     ta_contact_minutes_if_same_groups_each_week=weeks * s["ta_contact_minutes"])
        out[key] = s
    people = [s["min_utas_if_free_times_and_all_roles_uta"] for s in out.values()]
    return {"evidence_type": "public_simulation", "term": TERM, "courses": out,
            "contact_minutes_if_common_week": sum(s["ta_contact_minutes"] for s in out.values()),
            "min_utas_if_distinct_pools_and_common_week": None if None in people else sum(people),
            "observed_uta_staffing": None, "observed_enrollment": None}


def progress_rows():
    d = read(FILE)
    yield from progress(d, validate(d), "brown_cs_laboratory_teaching", FILE,
                        "系级描述未署学期。实验人数为教学规模，未见真实分班、具体工时、角色构成和排班。")


if __name__ == "__main__":
    cli(FILE, validate, collect)
