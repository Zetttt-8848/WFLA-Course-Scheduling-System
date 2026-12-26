"""Berkeley Economics first-year and transfer prerequisites and training routes, 2026-27."""
from __future__ import annotations

import re
from time import sleep

from ..common import check, digest, get, source_record
from .audit import cli, progress, read
from . import berkeley_econ_current as census

FILE = "berkeley_econ_paths.json"
SITE = "https://econ.berkeley.edu/"
HANDOUT = SITE + "sites/default/files/2026-04/26-27%20{}%20Student%20Advising%20Handout.pdf"
URLS = {"first_year": HANDOUT.format("Freshman"), "transfer": HANDOUT.format("Transfer"),
        "degree": SITE+"undergrad/current/major-requirements",
        "first_web": SITE+"undergraduate/admissions/first-years",
        "transfer_web": SITE+"undergraduate/admissions/transfer",
        "admission": SITE+"undergraduate/admissions/policies",
        "advice": SITE+"undergraduate/program/choosing-your-econ-core-courses"}
CORE = {"micro": ["ECON 100A", "ECON 101A"], "macro": ["ECON 100B", "ECON 101B", "UGBA 101B"],
        "econometrics": ["ECON 140", "ECON 141"]}
INTRO = ["ECON 1", "ECON 2"]
MATH = [["MATH 51", "MATH 16A"], ["MATH 52", "MATH 16B"]]
STATS = ["STAT 20", "STAT 21", "STAT W21", "DATA C88S", "DATA 89", "STAT 131A", "STAT 135",
         "STAT C140", "DATA C140"]


def _require(text, *parts):
    for x in parts:
        check(x in text, "Published rule changed: "+x[:40])


def _sample(first):
    theory = {"one_core_of": ["micro", "macro"]}
    if first:
        return [{"choose_one_each": [MATH[0]]}, {"choose_one_each": [MATH[1], INTRO]},
                {"choose_one_each": [STATS], **theory},
                {"one_core_of": list(CORE), "sample_apply": True}]
    return [{"choose_one_each": [STATS], **theory, "sample_apply": True},
            {**theory, "also_core": "econometrics"}, {"upper_elective_slots": 3}, {"upper_elective_slots": 2}]


def _handout(key, raw):
    import pymupdf
    with pymupdf.open(stream=raw, filetype="pdf") as file:
        p1, p2 = [" ".join(p.get_text().split()) for p in file]
    first = key == "first_year"
    _require(p1, "Information for "+("FRESHMEN" if first else "TRANSFERS"),
             "minimum grade of C (2.0) or higher in each of the prerequisite courses taken at Berkeley",
             "ECON 1 or ECON 2", "MATH 51", "or MATH 16A and", "MATH 52", "or MATH 16B",
             "STAT 20, STAT 21, STAT W21, DATA C88S, DATA 89, STAT 131A, STAT 135, or STAT/DATA C140",
             ("TWO" if first else "ONE")+" out of three core courses required",
             "all three are required to graduate", "ECON 100A or ECON 101A", "ECON 100B or ECON 101B",
             "ECON 140 or ECON 141", "At least one prerequisite in math or statistics must be completed at UC Berkeley",
             "ECON 101A instead of ECON 100A must successfully complete MATH 53 first",
             "UGBA 101A cannot be used as a prerequisite", "may take UGBA 101B",
             "THREE Core courses (recommended to complete before electives)",
             "FIVE Upper Division electives")
    _require(p2, "Updated 4/2026")
    sample = p1 if first else p2
    _require(sample, "STAT 20/21/W21/131A/135/140 or DATA C88S/89/C140 (choose one) - ECON 100A/101A* or 100B/101B**")
    if first:
        _require(p1, "their fifth semester at Berkeley or before accumulating 80 units (post-high school) -- whichever comes second",
                 "may apply with their last prerequisite course(s) in- progress",
                 "First Semester - MATH 51 or 16A Second Semester - MATH 52 or 16B - ECON 1 or 2 Third Semester - STAT",
                 "Fourth Semester (apply for the major) - ECON 100A/101A* or 100B/101B** or 140/141")
        timing = {"deadline": "later_of_term_five_or_before_80_units", "pending_last_prereqs_allowed": True}
    else:
        _require(p1, "in their first semester at Berkeley", "COMPLETED before their first semester",
                 "Equivalent to MATH 51 and 52 or MATH 16A and 16B", "equivalent to ECON 1")
        _require(p2, "First Semester (apply for the major) - STAT",
                 "Second Semester - ECON 100A/101A* or 100B/101B** - ECON 140/141 Third Semester",
                 "Third Semester"+" - Upper Division Economics Elective"*3+" Fourth Semester"+
                 " - Upper Division Economics Elective"*2)
        timing = {"deadline": "first_berkeley_semester", "expected_before_arrival": ["calculus_full_year",
                                                                                       "ECON 1 equivalent"]}
    return {"edition": "2026-04", "rules_page": 1, "sample_page": 1 if first else 2, "timing": timing,
            "intro": INTRO, "calculus_choose_one_each": MATH, "statistics_admission": STATS,
            "sample_statistics_spelling": "STAT 20/21/W21/131A/135/140 or DATA C88S/89/C140",
            "admission_core_buckets_required": 2 if first else 1, "cores": CORE, "graduation_core_buckets": 3,
            "graduation_electives": 5, "berkeley_prereq_minimum": "C", "min_local_math_or_stats": 1,
            "excluded_micro": "UGBA 101A", "math_before_101A": "MATH 53", "sample_terms": _sample(first)}


def _degree(text):
    _require(text, "STAT 88/DATA C88S, DATA 89, STAT C131A, STAT 135, -or- STAT/DATA C140",
             "only allowed to overlap a maximum of TWO upper division courses. This includes micro and/or macro",
             "All major courses must be taken for a letter grade", "A maximum of two approved upper-division courses",
             "courses transferred to UC Berkeley, courses taken through UCEAP, at summer school elsewhere",
             "Courses officially cross-listed with upper-division Economics courses do not count toward the two course maximum",
             "ECON 115 and HISTORY 160 are credit exclusive",
             "ECON C181 and UGBA 118 are considered by the university to be equivalent courses",
             "ECON 136 and/or ENGIN 120 will receive Economic elective credit only for the first course completed",
             "CYPLAN 113B and/or CYPLAN 160 will receive Economic elective credit only for the first course completed",
             "will not receive unit credit for ECON 136 if taken after UGBA 103",
             "will receive no credit for ECON C110/PS C135 after taking ECON 104")
    body = text.split("APPROVED ELECTIVES AT UC BERKELEY (last updated: 10/28/26)")[1]
    inside, outside = body.split("COURSES OUTSIDE THE ECONOMICS DEPARTMENT:")
    outside = outside.split("Shuttered Upper Division Electives:")[0]
    _require(inside, "Economics 128 Introduction to Sports Analytics and Sports Economics (new course starting Spring 2027)",
             "Economics 109 Introduction to Political Economy (new course starting Fall 2026)")
    labels = re.findall(r"Economics ([CH]?\d+[A-Z]?)(?=\s)", inside)
    cross = re.findall(r"Economics (C\d+[A-Z]?)\s+\(also listed as ([^)]*)\)", inside)
    other = re.findall(r"([A-Z]{3,} C?\d+[A-Z]?(?: / [A-Z]+ \d+)?)\*\*", outside)
    outside_2026 = re.findall(r"([A-Z]{3,} C?\d+[A-Z]?)\*\*[^*]+?\(approved Fall 2026\)", outside)
    return {"elective_list_date": "2026-10-28", "inside": ["ECON "+x for x in labels],
            "inside_also_listed_as": {"ECON "+k: re.findall(r"[A-Z]+ [A-Z]?\d+[A-Z]?", x) for k, x in cross},
            "outside_rows": [x.split(" / ") for x in other], "new_outside_fall_2026": outside_2026,
            "starts": {"ECON 128": "Spring 2027", "ECON 109": "Fall 2026"},
            "degree_statistics_spellings": ["STAT 88/DATA C88S", "STAT C131A", "STAT/DATA C140"],
            "double_major_upper_overlap_max": 2, "outside_upper_max": 2, "official_econ_crosslist_outside": False,
            "credit_exclusive": [["ECON 115", "HISTORY 160"], ["ECON C181", "UGBA 118"]],
            "first_only": [["ECON 136", "ENGIN 120"], ["CYPLAN 113B", "CYPLAN 160"]],
            "no_credit_after": {"ECON 136": "UGBA 103", "ECON C110": "ECON 104"}}

def _web(key, raw):
    from bs4 import BeautifulSoup
    html = BeautifulSoup(raw, "html.parser")
    t = " ".join((html.select_one("main") or html).get_text(" ", strip=True).split())
    if key == "degree":
        return _degree(t)
    if key == "admission":
        _require(t, "All prerequisite courses must be taken for a letter grade",
                 "All Intermediate Economics core prerequisites must be completed at UC Berkeley",
                 "ONE prerequisite may be attempted for a second time", "the exact same course must be taken",
                 "Students may repeat STAT 20 with STAT 21/W21, and vice versa",
                 "does not include units earned in high school",
                 "including both UC Berkeley and non-UC Berkeley units completed and in-progress",
                 "Withdrawn semesters do not count", "default to the terms in attendance limit",
                 "will not grant credit for STAT 20/21/W21 to students who have already completed STAT 2",
                 "the letter grade will be used in the admission review")
        return {"letter_grade_2026": True, "admission_cores_local": True,
                "repeat_failed_prereq_max_courses": 1, "exact_repeat_norm": True,
                "stat_20_repeat_exception": ["STAT 21", "STAT W21"],
                "stat_after_stat2": {"courses": ["STAT 20", "STAT 21", "STAT W21"],
                                     "admission_grade_counted": True, "academic_credit": False},
                "unit_window": "all_institutions_post_high_school_completed_and_in_progress",
                "withdrawn_terms_count": False, "unverified_units": "terms_in_attendance"}
    if key == "advice":
        _require(t, "Econ 101B has the same math requirements as the major (Math 52)",
                 "multivariable calculus, Math 53", "statistics (STAT 20 or equivalent)",
                 "requiring MATH 53 and 54", "the one-semester honors thesis track requires taking 2 out of 101A, 101B or 141",
                 "the one-year honors thesis track requires one of these three classes",
                 "The intermediate level classes can be taken in any order",
                 "The Econ Department does not enforce prerequisites so you may enroll")
        return {"advice_not_enrollment_gate": {"ECON 101B": ["MATH 52"], "ECON 101A": ["MATH 53"],
                                              "ECON 141": ["STAT 20 equivalent", "MATH 53", "MATH 54"]},
                "fixed_core_order": False, "quantitative_honors_pool": ["ECON 101A", "ECON 101B", "ECON 141"],
                "honors_thesis_core_min": {"one_semester": 2, "one_year": 1}}
    _require(t, "STAT 88/DATA C88S", "STAT 131A, STAT 135, or STAT/DATA C140",
             "UGBA 101B is considered outside the department", "UGBA 101A cannot be used")
    if key == "first_web":
        _require(t, "Economics major has SIX prerequisites", "prerequisite intermediate theory courses must be taken at UC Berkeley",
                 "Students may apply while in progress of completing any remaining prerequisites")
        return {"prereqs": 6, "local_core": True, "outside_macro": "UGBA 101B", "stat_alias": "STAT 88/DATA C88S"}
    _require(t, "There are five prerequisite courses", "The prerequisite intermediate theory course must be taken at UC Berkeley",
             "Starting Fall 2027, transfer students who select Economics on their UC Berkeley application are automatically declared",
             "STAT/COMPSCI/INFO C8 must be completed before or at the same time as STAT 88")
    return {"prereqs": 5, "local_core": True, "outside_macro": "UGBA 101B", "stat_alias": "STAT 88/DATA C88S",
            "STAT 88_prior_or_concurrent": "STAT/COMPSCI/INFO C8",
            "declared_on_transfer_if_applied_economics_from": "Fall 2027"}


def collect():
    d = {"school_id": "berkeley.edu", "term": "2026-27", "facts": {}, "sources": {}}
    for key, url in URLS.items():
        if d["facts"]:
            sleep(1.5)
        raw = get(url)
        facts = _handout(key, raw) if url.endswith(".pdf") else _web(key, raw)
        d["facts"][key] = facts
        d["sources"][key] = source_record(url, raw, facts)
    return d


def _joined(facts):
    by_course = {course: group for group, courses in CORE.items() for course in courses}
    degree = facts["degree"]
    electives = set(degree["inside"])
    for course in census.course_rows():
        code = course["course"]
        slot = by_course.get(code)
        if code in INTRO:
            slot = "introduction"
        if code in electives:
            slot = "upper_elective"
        yield {"course": code, "lecture_ccn": course["lecture_ccn"], "units": course["units"],
               "linked_ccns": course["discussion_ccns"], "enrolled": course["enrolled"],
               "displayed_limit": course["limit"], "role": slot,
               "also_listed_as_in_guide": degree["inside_also_listed_as"].get(code, []),
               "credit_for_this_student": None, "actual_major_enrollment": None}


def validate(d):
    f = d["facts"]
    check(d["school_id"] == "berkeley.edu" and d["term"] == "2026-27" and
          set(f) == set(d["sources"]) == set(URLS), "Coverage")
    for k, url in URLS.items():
        s = d["sources"][k]
        check(s["url"] == url and s["selected_sha256"] == digest(f[k]) and
              re.fullmatch("[a-f0-9]{64}", s["observed_sha256"]), "Selected source "+k)
    for key, web, first in (("first_year", "first_web", True), ("transfer", "transfer_web", False)):
        doc = f[key]
        check(doc["intro"] == INTRO and doc["calculus_choose_one_each"] == MATH and doc["cores"] == CORE and
              doc["statistics_admission"] == STATS and doc["sample_terms"] == _sample(first) and
              doc["admission_core_buckets_required"]+4 == f[web]["prereqs"] == (6 if first else 5) and
              doc["graduation_core_buckets"] == 3 and doc["graduation_electives"] == 5 and
              f[web]["outside_macro"] in CORE["macro"] and f[web]["local_core"], "Pathway "+key)
    degree = f["degree"]
    check(len(set(degree["inside"])) == len(degree["inside"]) == 60 and
          len({tuple(row) for row in degree["outside_rows"]}) == len(degree["outside_rows"]) == 26 and
          degree["new_outside_fall_2026"] == ["ENERES 140", "HISTORY 112D", "HISTORY 159C"] and
          len(degree["inside_also_listed_as"]) == 11 and degree["inside_also_listed_as"]["ECON C147"] ==
          ["COMPSCI C177"] and degree["outside_upper_max"] == degree["double_major_upper_overlap_max"] == 2,
          "Degree list")
    joined = list(_joined(f))
    check(len(joined) == 27 and {x["course"] for x in joined if not x["role"]} == {"ECON C3"},
          "Fall lecture coverage")
    sums = {role: sum(x["enrolled"] for x in joined if x["role"] == role)
            for role in ("introduction", *CORE, "upper_elective", None)}
    check(sum(sums.values()) == 5431, "Primary count")
    return [{"term": d["term"], "entry_paths": 2, "sample_terms": 8, "listed_inside_including_future": 60,
             "listed_outside_groups": 26, "crosslisted_econ_groups": 11,
             "fall_2026_roles": sum(bool(x["role"]) for x in joined),
             "fall_2026_unmapped": sum(not x["role"] for x in joined),
             "fall_2026_intro_instances": sums["introduction"], "fall_2026_core_instances": sum(sums[k] for k in CORE),
             "fall_2026_elective_instances": sums["upper_elective"], "fall_2026_other_instances": sums[None],
             "unique_econ_majors": None}]


def course_rows():
    d = read(FILE)
    validate(d)
    return list(_joined(d["facts"]))


def pathways():
    d = read(FILE)
    validate(d)
    return d["facts"]


def progress_rows():
    d = read(FILE)
    yield from progress(d, validate(d), "berkeley_econ_first_transfer_routes", FILE,
                        "sample_paths_not_class_assignments_or_major_enrollment_counts")


if __name__ == "__main__":
    cli(FILE, validate, collect)
