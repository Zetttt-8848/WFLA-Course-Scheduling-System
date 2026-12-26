"""Anonymous JHU CS workload, prerequisites and contact-time checks. No appointments inferred."""
import re

from university.policies import hopkins_cs as core
from university.policies import hopkins_links as links
from ..common import check, digest, get, source_record
from . import hopkins_cs as census
from .audit import cli, progress, read

FILE = "hopkins_roles.json"
CA = "https://cs.jhu.edu/course-assistants"
COURSES = "https://e-catalogue.jhu.edu/course-descriptions/computer_science_601/"
BS = "https://e-catalogue.jhu.edu/engineering/full-time-residential-programs/degree-programs/computer-science/computer-science-bs/computer-science-bs.pdf"
SOURCES = {"ca": CA, "catalog": COURSES, "plan": BS}
LABEL = "Mathematical Foundations for Computer Science"
MFCS = "EN.601.230"
LAB_EXCEPTIONS = ["Biology", "Physics"]


def _roles(raw):
    from bs4 import BeautifulSoup

    html = BeautifulSoup(raw, "html.parser")
    t = " ".join((html.find("main") or html.body).get_text(" ").split()).replace("–", "-")
    check(all(v in t for v in ("Gateway Computing, " + LABEL, "already taken and received a high grade",
                               "at least sophomore standing", "may not assist in a course you will be taking",
                               "upper-level or graduate student with prior CA experience",
                               "reading period and exams", "Fall 2026 & Spring 2027")), "CA guide changed")
    gpa = re.search(r"cumulative GPA of at least (\d\.\d)", t)
    head_gpa = re.search(r"Head CAs are required to have at least a (\d\.\d) GPA", t)
    hours = re.search(r"Regular CAs usually work (\d+)-(\d+) hours per week; lead CAs work about "
                      r"(\d+)-(\d+) hours per week; and head CAs average (\d+) hours a week", t, re.I)
    check(gpa and head_gpa and hours, "CA role definitions changed")
    a, b, c, d, e = map(int, hours.groups())
    return {"pay_period_caption": ["2026-fall", "2027-spring"], "regular_typical_hours": [a, b],
            "lead_approx_hours": [c, d], "head_average_hours": e, "includes_reading_and_exams": True,
            "minimum_gpa": gpa[1], "head_minimum_gpa": head_gpa[1], "minimum_standing": "sophomore",
            "no_concurrent_enrollment": True, "prior_course_high_grade": "threshold_unspecified",
            "head_expected_upper_level_and_prior_ca": True, "named_lead_course": LABEL,
            "actual_staff_count": None, "observed_hours": None, "uncommitted_hours": None}


def _catalog(raw):
    from bs4 import BeautifulSoup

    page = BeautifulSoup(raw, "html.parser")
    blocks = [" ".join(s.get_text(" ").split()) for s in page.select(".courseblock")]
    result = {}
    for code in core.CODES:
        item, = [b for b in blocks if b.startswith(code + ". ")]
        credit = re.search(r"(\d+) Credits?\.", item)
        check(credit, "Credits")
        result[code] = int(credit[1])
    desc, = [b for b in blocks if b.startswith(MFCS + ". ")]
    check(LABEL in desc and "Student may not enroll if taken EN.601.231 OR EN.601.431" in desc, "MFCS rule")
    return {"credits": result, "lead_example_code": MFCS, "prior_enrollment_bar": ["EN.601.231", "EN.601.431"],
            "bar_applies_to": MFCS, "course_specific_number_of_assistants": None}


def _plan(raw):
    import pymupdf

    with pymupdf.open(stream=raw, filetype="pdf") as f:
        p1, p4, p5, p6 = [" ".join(f[n-1].get_text(sort=True).split()) for n in (1, 4, 5, 6)]
    check("Fall 2026" in p1 and "degree-seeking students" in p1 and "Computer Science, Bachelor of Science" in p1,
          "Plan entry cohort")
    check(all(t in p4 for t in ("Option 1", "EN.601.230", "EN.553.171", "EN.553.172", "EN.601.431",
                                 "AMS double majors")), "Do not force the sample MFCS option")
    check("Sample Program" in p5 and "Hopkins Semester" in p6 and "two semesters of core science" in p6
          and "associated lab" in p6 and "exam credit for Biology and Physics" in p6
          and "waived from the corresponding lab" in p6 and "will not earn credit" in p6, "Science lab note")
    for p in (p5, p6):
        check(all(t in p for t in ("First Year", "Second Year", "First Semester Credits Second Semester",
                                    "EN.500.112 3 EN.601.124 or 164", "EN.601.220 (FA2 Computing",
                                    "EN.601.226 4 EN.601.229 3", "EN.601.230 4 EN.601.xxx")), "CS sample changed")
    return {"degree": "BS", "entry_cohort": "Fall 2026", "sample_pages": [5, 6],
            "science_terms": 2, "associated_labs": True, "exam_lab_waiver_without_credit": LAB_EXCEPTIONS,
            "nonunique_mfcs_path": True,
            "examples": [[1, 1, ["EN.500.112"]], [1, 2, ["EN.601.124", "EN.601.164"]],
                         [1, 2, ["EN.601.220"]], [2, 1, ["EN.601.226"]], [2, 1, [MFCS]],
                         [2, 2, ["EN.601.229"]]]}

def _minutes(clock):
    hour, minute = map(int, clock.split(":"))
    check(0 <= hour < 24 and 0 <= minute < 60, "Clock")
    return hour*60 + minute


def _spans(cards):
    slots = []
    for card in cards:
        for interval in card["intervals"]:
            a, b = _minutes(interval["start"]), _minutes(interval["end"])
            check(b > a, "Duration")
            days = interval["days"]
            check(days and len(set(days)) == len(days) and set(days) <= set("MTWRFSU"), "Meeting days")
            slots.append((card["course"], days, a, b))
    return slots


def _clock_counts(slots):
    """Compare ticket-minutes with a hypothetical single delivery per course and weekly pattern."""
    return {"interval_labels": len(slots), "distinct_course_periods": len(set(slots)),
            "ticket_minutes": sum(len(d)*(b-a) for _, d, a, b in slots),
            "one_per_course_period_minutes": sum(len(d)*(b-a) for _, d, a, b in set(slots))}


def _frame(annotations):
    low = {(r["course"], r["section"]): r for r in core.facts()}
    for key, section in low.items():
        annotation = annotations[key]
        check(all(section[field] == annotation[field] for field in (
            "course", "section", "school_id", "term", "intervals", "search_limit", "department_limit", "struck",
            "incoming_first_year_only")), "Lower-level clocks")
    result = {}
    for name, cards in (("lower", list(low.values())), ("reviewed", list(annotations.values()))):
        summary = {}
        for marker in ("source", "excluding_struck", "screened"):
            selected = [r for r in cards if marker == "source" or (marker == "excluding_struck" and not r["struck"])
                        or (marker == "screened" and not annotations[r["course"], r["section"]]["review_fields"])]
            summary[marker] = {"ticket_count": len(selected), **_clock_counts(_spans(selected))}
        result[name] = summary
    return result


def _local():
    annotations = links.annotations()
    classes = [r for r in census.primary_rows() if r["term"] == "AY 2026-27"]
    return {"counts": _frame(annotations), "lower_sha256": digest(list(core.facts())),
            "annotation_sha256": digest(list(annotations.values())),
            "ay_bs_by_year": {str(r["class_year"]): r["usable_count"] for r in classes},
            "actual_requests": None, "qualified_ca_count": None}


def collect():
    import time

    facts, sources = {}, {}
    for k, extract in (("ca", _roles), ("catalog", _catalog), ("plan", _plan)):
        if facts:
            time.sleep(3)
        raw = get(SOURCES[k])
        facts[k] = extract(raw)
        sources[k] = source_record(SOURCES[k], raw, facts[k])
    return {"school_id": "jhu.edu", "facts": facts, "sources": sources, "local": _local()}


def validate(data):
    facts = data["facts"]
    check(data["school_id"] == "jhu.edu" and set(facts) == set(data["sources"]) == set(SOURCES), "JHU scope")
    for k, url in SOURCES.items():
        s = data["sources"][k]
        check(s["url"] == url and s["selected_sha256"] == digest(facts[k]), k)
    ca, rule, plan = (facts[k] for k in SOURCES)
    check(ca["regular_typical_hours"] == [8, 10] and ca["lead_approx_hours"] == [10, 12]
          and ca["head_average_hours"] == 15 and ca["includes_reading_and_exams"] is True
          and ca["minimum_gpa"] == "3.0" and ca["head_minimum_gpa"] == "3.2"
          and ca["minimum_standing"] == "sophomore" and ca["no_concurrent_enrollment"] is True
          and ca["prior_course_high_grade"] == "threshold_unspecified"
          and ca["head_expected_upper_level_and_prior_ca"] is True and ca["named_lead_course"] == LABEL
          and ca["actual_staff_count"] is ca["observed_hours"] is ca["uncommitted_hours"] is None, "CA guide")
    check(rule["lead_example_code"] == rule["bar_applies_to"] == MFCS
          and rule["prior_enrollment_bar"] == ["EN.601.231", "EN.601.431"]
          and rule["course_specific_number_of_assistants"] is None
          and rule["credits"] == {r["course"]: r["credits"] for r in core.facts()}, "Catalog match")
    check(plan["entry_cohort"] == "Fall 2026" and plan["degree"] == "BS" and plan["sample_pages"] == [5, 6]
          and plan["associated_labs"] and plan["science_terms"] == 2 and plan["nonunique_mfcs_path"]
          and plan["exam_lab_waiver_without_credit"] == LAB_EXCEPTIONS
          and [r[2] for r in plan["examples"] if r[:2] == [2, 1]] == [["EN.601.226"], [MFCS]], "Sample guide")
    local = data["local"]
    check(local == _local() and local["ay_bs_by_year"] == {"1": 54, "2": 74, "3": 111, "4": 124}, "Frozen inputs")
    return [{"term": "2026-fall", **local["counts"][name]["excluding_struck"], "scope": name,
             "realized_ca_hours": None} for name in ("lower", "reviewed")]


def assistance_review(role, *, standing_met=None, gpa_met_for_role=None, taken_with_high_grade=None,
                      taking_concurrently=None, prior_ca=None, upper_level=None):
    """Anonymous scenario flags only. No individual records, selection or hiring decision."""
    check(role in ("regular", "lead", "head"), "Role")
    check(all(x is None or type(x) is bool for x in
              (standing_met, gpa_met_for_role, taken_with_high_grade, taking_concurrently, prior_ca, upper_level)),
          "Expect yes/no/unknown facts")
    checks = {"standing": standing_met, "role_gpa": gpa_met_for_role,
              "previous_course_grade": taken_with_high_grade,
              "not_enrolled": None if taking_concurrently is None else not taking_concurrently}
    recommended = {"prior_ca": prior_ca, "upper_level_or_graduate": upper_level} if role == "head" else {}
    return {"flags": [k for k, result in checks.items() if result is False],
            "unknown": [k for k, result in checks.items() if result is None],
            "guidance_to_review": [k for k, result in recommended.items() if result is not True],
            "appointment_confirmed": None, "availability": None}


def enrollment_review(course, *, prior_courses=None):
    """Additional directional catalog restriction only. No registration approval."""
    check(course in core.CODES, "Reviewed course codes only")
    check(prior_courses is None or (isinstance(prior_courses, (list, set, tuple, frozenset))
                                   and all(isinstance(k, str) for k in prior_courses)), "Prior course set")
    bars = ["EN.601.231", "EN.601.431"] if course == MFCS else []
    return {"enrollment_block_evidence": None if prior_courses is None else sorted(set(bars) & set(prior_courses)),
            "catalog_block_checked": bool(bars) and prior_courses is not None, "eligible": None}


def clock_rows():
    data = read(FILE)
    validate(data)
    lower = {(v["course"], v["section"]): v for v in core.facts()}
    for key, r in links.annotations().items():
        dated = lower.get(key)
        yield {k: r[k] for k in ("school_id", "term", "course", "section", "intervals", "review_fields",
                                   "search_source", "source", "department_limit", "search_limit", "struck",
                                   "explicit_cancel", "incoming_first_year_only")} | {
            "minutes_per_nominal_week": _clock_counts(_spans([r]))["ticket_minutes"],
            "first_verified_here": dated["first"] if dated else None,
            "last_verified_here": dated["last"] if dated else None,
            "lead_course_example": True if r["course"] == MFCS else None,
            "assigned_ca_count": None, "actual_lecturer_minutes": None, "actual_enrollment": None,
        }


def progress_rows():
    data = read(FILE)
    for row in validate(data):
        yield from progress(data, [row], "hopkins_role_context_" + row["scope"], FILE,
                            "reviewed_tickets_only_no_ca_assignment_or_realized_hours_or_year_level_requests")


if __name__ == "__main__":
    cli(FILE, validate, collect)
