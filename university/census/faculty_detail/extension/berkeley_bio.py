"""Paired public Berkeley lecture and section aggregates, Spring 2026. No person-level records."""
from __future__ import annotations

from datetime import date
from itertools import product

from ..common import check, digest, source_record
from .audit import cli, progress, read
from . import berkeley_sections as b

FILE = "berkeley_bio.json"
A, L = "BIOLOGY 1A", "BIOLOGY 1AL"
TYPES = {A: "DIS", L: "LAB"}
BASE = b.BASE + "content/2026-spring-biology-"
URLS = {A: BASE + "1a-001-lec-001", L: BASE + "1al-001-lec-001"}
CHECKS = {A: "21746", L: "21762"}
META = {
    "school_id": "berkeley.edu", "term": "Spring 2026", "source": "UC Berkeley Class Search",
    "selection": "Two named lecture sections plus every item in their Associated Sections panels. One independent child page each.",
    "fields": "Current Enrollment, Class Notes, Rules & Requirements, Hours & Workload, Associated Sections",
    "unit": "Section registrations as displayed. Section enrollment limits and open counts are reported system values.",
    "capture": "Post-term page snapshots. Access date is not the enrollment census date. Enrollment is closed.",
    "clocks": "Local date ranges. Days MTWRFSU. Minute of day for printed start and end. Do not extend :59 or :29.",
    "crosscheck": CHECKS, "child_dates": "Only independently opened child pages supply child dates.",
    "missing": ["cross-course student intersection", "total distinct undergraduates", "student identifiers",
                "current vacancies", "applicable lab physical seat limits", "individual exemptions",
                "instructor availability", "specific holidays", "actual exam attendance"],
}


def policies(code, page):
    notes = b.clean(page.select_one("#section-class-notes"))
    req = b.clean(page.select_one("#section-rules-requirements"))
    load = next(b.clean(x) for x in page.select("section.collapsable")
                if b.clean(x.select_one("h3")) == "Hours & Workload")
    for phrase in ("Enrollment is now closed", "3-8 Terms in Attendance",
                   "1 or 2 Terms in Attendance", "restricted from being enrolled through Sunday January 25th",
                   "will not be enrolled from the waitlist until after 1/25/26", "Time conflicts are not allowed",
                   "Do not schedule any conflicts with exams", "Class schedule time conflicts will not be accommodated"):
        check(phrase in notes, "Notes " + code + " " + phrase)
    for phrase in ("CHEM 1A with minimum grades of C-", "CHEM 4A with minimum grade of C-",
                   "AP Chem with minimum score of 4", "Chem HL IB with minimum score of 5",
                   "GCE A-Level Chem with minimum grade of C", "Course is not repeatable for credit"):
        check(phrase in req, "Requirements " + phrase)
    common = {"closed": True, "terms_initial_priority": [3, 8], "terms_1_2_restricted_through": "2026-01-25",
              "conflicts_permitted": False, "repeat_for_credit": False,
              "chemistry_one_of": {"CHEM 1A": "C-", "CHEM 4A": "C-", "AP Chemistry": 4,
                                   "IB Chemistry HL": 5, "GCE A-Level Chemistry": "C"}}
    if code == A:
        check("not required to also enroll in Biology 1AL in the same term" in notes and
              "Midterm Exam 1: Monday February 23, 8:00-9:00 AM" in notes and
              "Midterm Exam 2: Wednesday April 8, 8:00-9:00 AM" in notes and
              "Final Exam: Monday May 11, 8:00 to 11:00 AM" in notes, "1A dates")
        check("3 hours of instructor presentation" in load and "5 hours of outside work" in load and
              "1 hours of the exchange of opinions" in load, "1A load")
        return {**common, "companion_required": False, "hours_per_week": {"presentation": 3, "outside": 5, "discussion": 1},
                "exam_windows": [["2026-02-23", 480, 540], ["2026-04-08", 480, 540], ["2026-05-11", 480, 660]],
                "midterms_during_lecture": True}
    check("requires prior or concurrent enrollment in Biology 1A" in notes and
          "Being on the waitlist for Biology 1A is not sufficient" in notes and "Corequisite: BIOLOGY 1A." in req and
          "Lab Section Meeting will be during the week of January 26-30" in notes and
          "Attendance in the first week of lab is required to remain enrolled" in notes and
          "March 18, 8:00-10:00 PM" in notes and "April 29, 8:00-10:00 PM" in notes, "1AL rules")
    check("3 hours of instructional experiences requiring special laboratory equipment" in load and
          "1.5 hours of outside work" in load and "1.5 hours of instructor presentation" in load, "1AL load")
    return {**common, "requires_prior_or_concurrent": A, "companion_waitlist_sufficient": False,
            "first_lab_week_attendance_required": ["2026-01-26", "2026-01-30"],
            "hours_per_week": {"lab": 3, "outside": 1.5, "presentation": 1.5},
            "exam_windows": [["2026-03-18", 1200, 1320], ["2026-04-29", 1200, 1320]]}


def weekly_clash(one, other):
    """Only check recurring clock overlap. Dates, holidays, travel and individual exceptions are unknown."""
    matches = []
    for left, right in product(one["meetings"], other["meetings"]):
        check(all(row["days"] and row["start"] is not None and row["end"] is not None
                  for row in (left, right)), "Missing clock")
        if set(left["days"]) & set(right["days"]) and max(left["start"], right["start"]) < min(left["end"], right["end"]):
            matches.append(True)
    check(one["meetings"] and other["meetings"], "Empty meetings")
    return bool(matches)


def collect():
    facts, sources = {}, {}
    for key, url in URLS.items():
        parent, raw, page = b.main_page(url)
        facts[key] = {"class": parent, "rules": policies(key, page)}
        sources[key] = source_record(url, raw, facts[key])
        link, test = key + " associated", key + " sample"
        facts[link], sources[link] = b.associated(parent)
        target, = [r for r in facts[link] if r["class_number"] == CHECKS[key]]
        checked, raw, _ = b.main_page(target["url"])
        facts[test] = checked
        sources[test] = source_record(target["url"], raw, checked)
    d = {**META, "facts": facts, "sources": sources, "controls": controls(facts)}
    validate(d)
    return d


def controls(f):
    totals = {}
    ids = set()
    for code, kind in TYPES.items():
        parent, rows = f[code]["class"], f[code + " associated"]
        check(parent["course"] == code and parent["kind"] == "LEC" and parent["term"] == META["term"] and
              parent["units"] in (2, 3) and parent["url"] == URLS[code] and parent["section"] == "001",
              "Principal " + code)
        totals[code] = b.margins(parent, rows)
        check(all(r["course"] == code and r["kind"] == kind and r["term"] == META["term"] and
                  r["mode"] == "In-Person Instruction" and not weekly_clash(parent, r) for r in rows), "Association")
        for row in [parent, *rows]:
            check(row["class_number"] not in ids, "Repeated registration number")
            ids.add(row["class_number"])
        check(not totals[code]["open_minus_limit_less_enrolled"] and
              totals[code]["child_sum_minus_parent"]["enrolled"] == 0, "Enrollment margins")
        chosen, = [r for r in rows if r["class_number"] == CHECKS[code]]
        b.crosscheck(f[code + " sample"], chosen)
        check(f[code + " sample"]["url"] == chosen["url"], "Sample source")
        for when, start, end in f[code]["rules"]["exam_windows"]:
            check(date.fromisoformat(when).year == 2026 and 0 <= start < end <= 1440, "Spring exam date")
    a, lab = f[A + " associated"], f[L + " associated"]
    return {"courses": totals, "registrations_keys": len(ids),
            "unweighted_component_pairs": len(a)*len(lab),
            "weekly_component_clashes_not_student_counts": sum(weekly_clash(p, q) for p, q in product(a, lab)),
            "cross_course_intersection": None, "shared_upper_bound_if_one_registration_per_course":
                min(f[code]["class"]["enrolled"] for code in TYPES)}


def validate(d):
    f, sources = d["facts"], d["sources"]
    check(all(d[k] == v for k, v in META.items()) and set(sources) == set(f) ==
          {k + suffix for k in TYPES for suffix in ("", " associated", " sample")}, "Scope")
    for code, parent_url in URLS.items():
        for suffix, url in [("", parent_url), (" associated", f[code]["class"]["associated_url"]),
                            (" sample", f[code + " sample"]["url"])]:
            key = code + suffix
            check(sources[key]["url"] == url and sources[key]["selected_sha256"] == digest(f[key]), "Source " + key)
    check(controls(f) == d["controls"], "Section reconciliation")
    return [{"term": d["term"], "lectures": 2, "linked_components": d["controls"]["registrations_keys"]-2,
             "component_pages_independently_checked": len(CHECKS),
             "parent_counts": {c: f[c]["class"]["enrolled"] for c in TYPES},
             "verified_student_intersection": None}]


def class_rows():
    d = read(FILE)
    validate(d)
    f = d["facts"]
    for code in TYPES:
        parent = f[code]["class"]
        for row in [parent, *f[code + " associated"]]:
            sample = row["class_number"] == CHECKS[code]
            if sample:
                row = f[code + " sample"]
            yield {**row, "school_id": "berkeley.edu", "parent_number": parent["class_number"],
                   "source": row["url"] if sample or row is parent else parent["associated_url"],
                   "effective_capacity": None, "closed": True, "course_units": parent["units"]}


def linked_options():
    """Published lecture + one associated section candidate. No claims about live seat eligibility."""
    rows = list(class_rows())
    primary = {r["class_number"]: r for r in rows if r["kind"] == "LEC"}
    for row in rows:
        if row["kind"] == "LEC":
            continue
        yield {"parent": primary[row["parent_number"]], "component": row, "actual_student_intersection": None}


def registration_checks(course, *, on_date, attended_terms, bio_1a_status, chemistry_approved=None):
    """Limited historical screen on course rules, without any identifiers or seat allocation."""
    d = read(FILE)
    validate(d)
    check(course in TYPES and type(attended_terms) is int and attended_terms > 0, "Course or attendance term")
    check(isinstance(on_date, str) and len(on_date) == 10, "Use YYYY-MM-DD")
    day = date.fromisoformat(on_date)
    check(day.isoformat() == on_date and "2026-01-01" <= on_date <= "2026-05-08",
          "This screen covers January through the end of the listed Spring 2026 meeting range only")
    check(bio_1a_status in ("prior_completed", "enrolled", "waitlisted", "none", "unknown"), "Companion status")
    check(chemistry_approved is None or type(chemistry_approved) is bool, "Chemistry decision")
    rule = d["facts"][course]["rules"]
    blocked, unknown = [], []
    if chemistry_approved is False:
        blocked.append("chemistry_not_satisfied")
    if chemistry_approved is None:
        unknown.append("chemistry_not_confirmed")
    if attended_terms < 3 and on_date <= rule["terms_1_2_restricted_through"]:
        blocked.append("reserved_for_terms_3_8")
    if attended_terms > 8:
        unknown.append("attendance_outside_listed_range")
    if course == L:
        if bio_1a_status in ("none", "waitlisted"):
            blocked.append("bio_1a_prior_or_concurrent_required")
        if bio_1a_status == "unknown":
            unknown.append("bio_1a_not_confirmed")
    if course == A and bio_1a_status == "prior_completed":
        blocked.append("no_repeat_credit")
    return {"blocked": blocked, "unknown": unknown, "one_or_more_rule_violations": bool(blocked),
            "registration_authorized": None, "snapshot_enrollment_closed": rule["closed"]}


def progress_rows():
    d = read(FILE)
    yield from progress(d, validate(d), "berkeley_spring_biology_linked_classes", FILE,
                        "post_term_snapshot_no_individual_requests_or_enrollment_intersection_no_live_capacity")


if __name__ == "__main__":
    cli(FILE, validate, collect)
