"""UChicago undergraduate scope and first-year priorities. No numerical demand inferred."""
import re

from ..common import check, digest, get, source_record
from .audit import cli, progress, read

FILE = "chicago_entry.json"
URLS = {
    "pme": "https://pme.uchicago.edu/sites/default/files/2026-10/PME%20One-Page%20Fact%20Sheet%20FY27_FINAL.pdf",
    "pathways": "https://pme.uchicago.edu/academics/undergraduate-programs/faqs",
    "convocation_2026": "https://pme.uchicago.edu/news-events/news/convocation-2026-getting-ready-change-world",
    "convocation_2025": "https://pme.uchicago.edu/news-events/news/convocation-2025-meet-four-uchicago-engineering-graduates-poised-change-world",
    "first_quarter": "https://college.uchicago.edu/new-student-advising/registering-autumn-courses",
}
CATEGORIES = ["Humanities", "Arts", "Civilization Studies", "Biological Sciences", "Physical Sciences",
              "Mathematics", "Language", "Other"]
FIELDS = ["Mathematics", "General physics", "General chemistry", "Humanities"]


def _pme(raw):
    import pymupdf

    with pymupdf.open(stream=raw, filetype="pdf") as doc:
        text = " ".join(doc[0].get_text().split())
    check("THE UCHICAGO PRITZKER SCHOOL OF MOLECULAR ENGINEERING" in text, "PME scope")
    staff = re.search(r"(\d+) faculty members, including (\d+) joint appointments", text)
    students = re.search(r"(\d+) undergraduate students", text)
    check(staff and students, "PME definitions")
    return {"edition_by_filename": "FY27", "census_term": None, "undergraduates": int(students[1]),
            "faculty_members": int(staff[1]), "including_joint_appointments": int(staff[2]),
            "major_only_count": None, "instructors_of_undergraduates": None, "faculty_fte": None}


def _advice(text):
    check(all(s in text for s in ("mathematics, general physics, and general chemistry requirements during their first year",
                                  "Students should also register for a humanities sequence in their first year",
                                  "placed into MATH 13100", "mathematics, general chemistry, and humanities sequences",
                                  "in their second year, to complete the math and general physics requirements",
                                  "first course in molecular engineering during their third year",
                                  "Engineering Principles I course during the Autumn Quarter of their second year",
                                  "engineering sequence during the Autumn Quarter of their third year")), "Path guidance")
    return {"year": None, "program": "Molecular Engineering", "first_sequence_course": "Engineering Principles I",
            "routes": [
                {"scope": "usual", "year_one": list(FIELDS), "year_two_followup": None,
                 "start_year": 2, "students": None},
                {"scope": "MATH 13100 placement", "year_one": [FIELDS[0], FIELDS[2], FIELDS[3]],
                 "year_two_followup": FIELDS[:2], "start_year": 3, "students": None}]}


def _requests(text):
    check(all(t in text for t in ("Autumn 2026", "three or four courses (300 or 400 units of credit)",
                                  "All first year students will enroll in the Humanities for their first quarter",
                                  "picking and ranking your selections is NOT first-come, first-serve",
                                  "prioritized each category and each class section within each category",
                                  "You will see the following categories: " + " ".join(CATEGORIES) + " (elective",
                                  "request more than three or four courses and more than one section",
                                  "August 17-21", "August 221")), "First-year categories or deadline wording changed")
    return {"term": "Autumn 2026", "first_year_only": True, "course_unit_options": [[3, 300], [4, 400]],
            "required_area": "Humanities", "rank_categories": list(CATEGORIES),
            "rank_sections_within_category": True, "first_come_first_served": False,
            "additional_requests_recommended": True, "deadline": None, "deadline_conflict": True,
            "actual_requests": None}


def collect():
    import time
    from bs4 import BeautifulSoup

    sources, facts = {}, {}
    for key, url in URLS.items():
        if sources:
            time.sleep(2)
        raw = get(url)
        if key == "pme":
            fact = _pme(raw)
        else:
            html = BeautifulSoup(raw, "html.parser")
            text = " ".join((html.find("main") or html.body).get_text(" ").split())
            if key == "pathways":
                fact = _advice(text)
            elif key == "first_quarter":
                fact = _requests(text)
            else:
                m = re.search(r"(\d+) undergraduate Molecular Engineering majors as part of the class of (\d+)", text)
                check(m and str(m[2]) == key[-4:], "Convocation scope")
                fact = {"class_year": int(m[2]), "announced_undergraduate_majors": int(m[1]),
                        "verified_degree_completions": None}
        facts[key] = fact
        sources[key] = source_record(url, raw, fact)
    return {"school_id": "uchicago.edu", "facts": facts, "sources": sources}


def validate(data):
    facts = data["facts"]
    check(data["school_id"] == "uchicago.edu" and set(facts) == set(data["sources"]) == set(URLS), "Scope")
    for key, url in URLS.items():
        source = data["sources"][key]
        check(source["url"] == url and source["selected_sha256"] == digest(facts[key]), key)
    p, r, q = (facts[key] for key in ("pme", "pathways", "first_quarter"))
    check(p == {"edition_by_filename": "FY27", "census_term": None, "undergraduates": 165,
                "faculty_members": 45, "including_joint_appointments": 10, "major_only_count": None,
                "instructors_of_undergraduates": None, "faculty_fte": None}, "Do not infer unique teachers")
    check(r["program"] == "Molecular Engineering" and r["first_sequence_course"] == "Engineering Principles I"
          and r["year"] is None and [v["scope"] for v in r["routes"]] == ["usual", "MATH 13100 placement"]
          and [v["start_year"] for v in r["routes"]] == [2, 3]
          and [v["year_one"] for v in r["routes"]] == [FIELDS, [FIELDS[0], FIELDS[2], FIELDS[3]]]
          and [v["year_two_followup"] for v in r["routes"]] == [None, FIELDS[:2]]
          and all(v["students"] is None for v in r["routes"]), "Advisory branches")
    check(q == {"term": "Autumn 2026", "first_year_only": True, "course_unit_options": [[3, 300], [4, 400]],
                "required_area": "Humanities", "rank_categories": CATEGORIES,
                "rank_sections_within_category": True, "first_come_first_served": False,
                "additional_requests_recommended": True, "deadline": None, "deadline_conflict": True,
                "actual_requests": None}, "First-year categories")
    rows = [{"term": "PME FY27 file", "faculty_members": p["faculty_members"], "undergraduates": p["undergraduates"],
             "including_joint_appointments": p["including_joint_appointments"]},
            {"term": "PME undated", "advisory_routes": len(r["routes"])},
            {"term": "Autumn 2026 first-year", "categories": len(q["rank_categories"]), "required": q["required_area"]}]
    for y, n in ((2025, 46), (2026, 52)):
        event = facts[f"convocation_{y}"]
        check(event == {"class_year": y, "announced_undergraduate_majors": n,
                        "verified_degree_completions": None}, "Convocation announcements")
        rows.append({"term": f"PME Class of {y}", "announced_undergraduate_majors": n})
    return rows


def request_context():
    """Separate first-year priority syntax from undated PME subject recommendations."""
    data = read(FILE)
    validate(data)
    return {k: data["facts"][k] for k in ("first_quarter", "pathways")}


def progress_rows():
    data = read(FILE)
    yield from progress(data, validate(data), "uchicago_priority_and_pme_context", FILE,
                        "first_year_priority_policy_no_real_choices_or_pme_route_counts_or_actual_staff_load")


if __name__ == "__main__":
    cli(FILE, validate, collect)
