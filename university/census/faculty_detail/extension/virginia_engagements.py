"""UVA A&S first-year Engagements: direct program rules and separate, provisional indexed references."""
from __future__ import annotations

from time import sleep

from ..common import check, digest, get, source_record
from .audit import cli, progress, read

FILE = "virginia_engagements.json"
URLS = {
    "requirements": "https://gened.as.virginia.edu/college-curriculum-requirements",
    "checklist": "https://gened.as.virginia.edu/engagements-pathway-checklist",
    "faq": "https://gened.as.virginia.edu/frequently-asked-questions-0",
    "calendar": "https://college.as.virginia.edu/calendar/2026-2027-academic-calendar",
    "swap": "https://college.as.virginia.edu/engagement-swap-form-and-instructions",
    "changes": "https://college.as.virginia.edu/schedule-changes-add-drop-withdraw"
}
CODES = ("EGMT 1510", "EGMT 1520", "EGMT 1530", "EGMT 1540")
META = {
    "school_id": "virginia.edu", "term": "Fall 2026",
    "scope": "Arts & Sciences Engagements Pathway first-year students only. Curriculum pages undated, fall deadlines term-specific.",
    "unit": "Course components, each two credits. A paired 14-week instance has a shared faculty and topic constraint.",
    "limits": ["no official roster", "no full list of active pairs", "no actual section clocks or instructor assignments",
               "no number of faculty available", "no formal permission to swap", "no assumed eligibility for other pathways"],
}

# The following pages were visible in the public web index. They are NOT counted
# as direct captures or a verified fall offering. No access restriction was bypassed.
INDEXED = {
    "method": "Manual transcription of public search index of UVA pages, reviewed 2026-12-26. Not included in replay.",
    "status": "reference_only_pending_direct_verification",
    "paired_example": {
        "url": "https://engagements.as.virginia.edu/courses/egmt-15201540-goods-and-uses-university",
        "locator": "EGMT 1520/1540 title, note above the description, and first paragraph",
        "term": "Fall, year not shown", "courses": ["EGMT 1520", "EGMT 1540"], "enroll_in_sessions": [1, 2],
        "weeks": 14, "inconsistency": "The note labels 1520 as Differences. Curriculum and body identify Empirical.",
    },
    "teaching_examples": {
        "url": "https://engagements.as.virginia.edu/call-college-fellows",
        "locator": "Types of College Fellows and College Fellow Course Release table and notes",
        "application_deadline": "2026-09-25", "teaching_year": None,
        "standard_contracts": {"T/TT": [2, 2], "AGFM": [3, 3]},
        "two_year_appointment_annual_loads": [
            {"faculty": "T/TT", "advising": True, "seven_week_EGMT": 3, "department_semester": 0},
            {"faculty": "AGFM", "advising": True, "seven_week_EGMT": 3, "department_semester": 2},
            {"faculty": "T/TT", "advising": False, "seven_week_EGMT": 4, "department_semester": 0},
            {"faculty": "AGFM", "advising": False, "seven_week_EGMT": 4, "department_semester": 2}],
        "limited_engagement": {"additional_EGMT": 1, "quarter": 1, "seat_cap": 20, "release": 0},
        "annual_department_release_for_advising": 1,
        "warning": "Individual contracts vary. One seven-week EGMT counted as one semester course in this chart only.",
    },
}


def require(text, *phrases):
    for phrase in phrases:
        check(phrase in text, "Unconfirmed UVA phrase " + phrase)


def extract(key, text):
    if key == "requirements":
        require(text, *CODES, "complete one 2-credit course in each of the four Engagements (totaling 8 credits)",
                "two consecutive 7-week Engagements in each semester", "Other Engagement courses meet for 14 weeks",
                "(co-requisites) and must be taken together", "same Engagement Faculty and share an Engagement theme",
                "should not enroll in more than 4 Engagement credits in a given semester")
        return {"annual_components": list(CODES), "credits_each": 2, "year_credits": 8, "normal_semester_credits": 4,
                "sequential_weeks": [7, 7], "paired_weeks": 14, "paired_requires_both": True,
                "paired_shared_faculty_and_theme": True}
    if key == "checklist":
        require(text, "one section of EGMT 1510, 1520, 1530, & 1540 during your first year",
                'one EGMT course in each "Quarter" (2 classes / 4 credits per semester)')
        return {"annual_components": list(CODES), "per_quarter": 1, "semester_components": 2, "semester_credits": 4}
    if key == "faq":
        require(text, "only students in the Engagements Pathway complete Engagement courses",
                "during their first year", "one 2-credit course from each of the four categories")
        return {"pathway": "Engagements", "first_year_only": True, "credits_each": 2}
    if key == "calendar":
        require(text, "2026-2027 Academic Calendar", "August 25, 2026 Classes begin",
                "August 31, 2026 Deadline to add or drop Quarter 1 Engagements courses.",
                "October 21, 2026 Deadline to add or drop Quarter 2 Engagements courses.",
                "December 8, 2026 Last Day of Classes")
        return {"instruction_extent": ["2026-08-25", "2026-12-08"],
                "add_drop_date": {"Q1": "2026-08-31", "Q2": "2026-10-21"}}
    if key == "swap":
        require(text, "October 5, 2026 no later than 4:00 p.m for 2nd-quarter swaps only",
                "11:59pm on September 9, 2026", "11:59pm on October 28, 2026",
                "Q1 Course swap after the Engagement Swap Deadline of August 31",
                "Q2 Course swap before the Add/drop Deadline of October 21",
                "currently enrolled in more than 18 credits")
        return {"Q2_reopens_no_later_than": "2026-10-05T16:00",
                "form_deadline": {"Q1": "2026-09-09T23:59", "Q2": "2026-10-28T23:59"},
                "listed_scenarios": ["Q1_after_Aug31", "Q2_before_Oct21", "more_than_18_registered_credits"]}
    check(key == "changes", "Unknown page")
    require(text, "You cannot withdraw from EGMT courses")
    return {"withdraw_for_W": False}


def collect():
    from bs4 import BeautifulSoup

    facts, sources = {}, {}
    for key, url in URLS.items():
        raw = get(url)
        document = BeautifulSoup(raw, "html.parser")
        content = " ".join((document.find("main") or document.body).get_text(" ").split())
        facts[key] = extract(key, content)
        sources[key] = source_record(url, raw, facts[key])
        sleep(.6)
    return {**META, "facts": facts, "sources": sources, "provisional_index": INDEXED}


def validate(d):
    f, sources = d["facts"], d["sources"]
    check(all(d[k] == v for k, v in META.items()) and set(f) == set(sources) == set(URLS), "Engagements scope")
    for name, url in URLS.items():
        check(sources[name]["url"] == url and sources[name]["selected_sha256"] == digest(f[name]), "Source " + name)
    req, check_list = f["requirements"], f["checklist"]
    check(req["annual_components"] == check_list["annual_components"] == list(CODES), "Annual components")
    check(req["year_credits"] == len(CODES) * f["faq"]["credits_each"] ==
          2 * check_list["semester_credits"] == 2 * req["normal_semester_credits"], "Credit reconciliation")
    deadlines = f["calendar"]["add_drop_date"]
    check(deadlines["Q1"] < f["swap"]["form_deadline"]["Q1"] < f["swap"]["Q2_reopens_no_later_than"] <
          deadlines["Q2"] < f["swap"]["form_deadline"]["Q2"], "Deadline chronology")
    check(d["provisional_index"] == INDEXED, "Unreviewed indexed claim")
    ledger = INDEXED["teaching_examples"]
    for row in ledger["two_year_appointment_annual_loads"]:
        nominal = sum(ledger["standard_contracts"][row["faculty"]])
        check(row["seven_week_EGMT"] + row["department_semester"] + int(row["advising"]) == nominal,
              "Annual assignment and advising release")
    return [{"term": d["term"], "primary_pages": len(sources), "required_courses": len(CODES),
             "annual_credits": req["year_credits"], "actual_paired_sections": None, "available_teaching_load": None}]

def annual_pattern(fall, spring, *, paired_semesters=()):
    """Structural requirement for an Engagements-pathway first-year. Not a list of actual sections or permissible pairs."""
    d = read(FILE)
    validate(d)
    check(isinstance(paired_semesters, (tuple, list)) and set(paired_semesters) <= {"fall", "spring"}, "Pair terms")
    for seq in (fall, spring):
        check(isinstance(seq, (tuple, list)) and len(seq) == 2 and all(v in CODES for v in seq), "Two components")
    check(set(fall) | set(spring) == set(CODES), "One of each category")
    rows = []
    for term, seq, start in [("fall", fall, 1), ("spring", spring, 3)]:
        paired = term in paired_semesters
        rows.append({"semester": term, "courses": list(seq), "credits": 4, "quarters": [start, start+1],
                     "pattern": "co_requisite_14_weeks" if paired else "successive_7_weeks",
                     "requires_official_pair": paired, "requires_shared_faculty_and_theme": paired,
                     "confirmed_section_numbers": None, "actual_enrollment": None})
    return {"scope": "A&S Engagements first-year only", "evidence_type": "public_simulation",
            "annual_credits": 8, "semesters": rows, "actual_offerings_verified": False}


def deadlines(quarter):
    """Fall 2026 local cutoffs; submission deadlines do not extend ordinary add/drop."""
    d = read(FILE)
    validate(d)
    check(quarter in ("Q1", "Q2"), "Only Fall 2026 Q1/Q2")
    f = d["facts"]
    return {"quarter": quarter, "add_drop_date": f["calendar"]["add_drop_date"][quarter],
            "swap_form_deadline": f["swap"]["form_deadline"][quarter],
            "listed_scenarios": [s for s in f["swap"]["listed_scenarios"] if s.startswith((quarter, "more_than"))],
            "reopens_no_later_than": f["swap"]["Q2_reopens_no_later_than"] if quarter == "Q2" else None,
            "withdraw_for_W": f["changes"]["withdraw_for_W"], "permission": None}


def indexed_annual_budgets():
    """Provisional scenarios only. Do not combine this reduced load with an unchanged departmental contract."""
    d = read(FILE)
    validate(d)
    chart = d["provisional_index"]["teaching_examples"]
    for r in chart["two_year_appointment_annual_loads"]:
        yield {**r, "nominal": sum(chart["standard_contracts"][r["faculty"]]),
               "scope": d["provisional_index"]["status"], "source": chart["url"],
               "evidence_type": "public_simulation", "actual_faculty": None, "semester_allocation": None,
               "general_section_cap": None}


def progress_rows():
    d = read(FILE)
    yield from progress(d, validate(d), "virginia_engagements_first_year_components", FILE,
                        "program_rules_only_no_confirmed_pairs_or_annual_staff_availability")


if __name__ == "__main__":
    cli(FILE, validate, collect)
