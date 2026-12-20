"""Selected, source-specific course checks. No implicit permission or cohort transfer."""
from __future__ import annotations

from .charts import AI_TRACKS
from .records import SOURCES, code

DEPARTMENT = "https://www.cs.usc.edu/academic-programs/undergrad/"
EXAM = "https://www.cs.usc.edu/challenge-exams/"
DEGREES = {
    "CS": "computer-science",
    "CSGA": "computer-science-games",
    "CSBA": "computer-science-business-administration",
    "CECS": "computer-engineering-and-computer-science",
}
# This table belongs only to the CS B.S. detail sheet, not all CS offerings.
CS_PREREQUISITES = {
    "CSCI 103L": ["CSCI 102"],
    "CSCI 104L": ["CSCI 103", "CSCI 170"],
    "CSCI 170": ["CSCI 102"],
    "CSCI 201L": ["CSCI 104"],
    "CSCI 270": ["CSCI 104", "CSCI 170"],
    "CSCI 310": ["CSCI 201"],
    "CSCI 350": ["CSCI 201", "CSCI 356"],
    "CSCI 353": ["CSCI 201"],
    "CSCI 356": ["CSCI 104"],
    "CSCI 360": ["CSCI 104", "CSCI 170"],
    "CSCI 401": ["CSCI 270", "CSCI 310"],
    "CSCI 404": ["CSCI 201", "CSCI 270", "TAC 466"],
    "EE 109": ["CSCI 102"],
}


def evidence():
    def fact(key, page, kind, rule, fields, url=None):
        return {"file": key, "page_or_field": page, "rule": kind, "target": rule,
                "fields": fields, "accessed": SOURCES["retrieved"],
                "source": url or SOURCES["files"][key]["url"], "effective_cohort": None}
    yield fact("CS", 1, "entry_to_103", "CSCI 103",
               {"any_of": [{"AP_Computer_Science_A": [4, 5]}, {"CSCI_102_challenge": "pass"}]})
    yield fact("CS", "CSCI 102", "exam_not_needed", "CSCI 102 placement",
               {"AP_Computer_Science_A": [4, 5]}, EXAM)
    for key, slug in DEGREES.items():
        grades = ["CSCI 103", "CSCI 170", "CSCI 104", "CSCI 201"]
        if key == "CS":
            grades.insert(0, "CSCI 102")
        for page in ([2, 4] if key == "CECS" else [2]):
            yield fact(key, page, "minimum_qualifying_grade", "core", {
                "courses": grades, "minimum": "C", "grade_points": 2,
                "max_retakes": 1, "department_approval": True})
        yield fact(key, "core grades", "department_grade_list", "core", {
            "courses": ["CSCI 102L", "CSCI 103L", "CSCI 170", "CSCI 104L", "CSCI 201L"],
            "minimum": "C", "grade_points": 2, "max_retakes": 1,
            "differences_excluding_suffixes": [] if key == "CS" else ["CSCI 102"]},
            DEPARTMENT + slug + "/")
    for subject, prerequisites in CS_PREREQUISITES.items():
        yield fact("CS", 2, "prerequisite", subject, {"all_of": prerequisites})
    for group, options in [("physical-E", ["CHEM 105a", "CHEM 115a", "PHYS 151", "PHYS 161"]),
                           ("life-D", ["BISC 120", "BISC 121", "BISC 220"])]:
        yield fact("CS", 2, "science_options", group, {"choose": 1, "units": 4, "options": options})
    yield fact("CS", 2, "technical_electives", "CSCI",
               {"min_courses": 4, "units_each": 4, "min_units": 16,
                "levels": [300, 400], "exclude_required_major_courses": True})
    yield fact("CS", 2, "GESM", "GESM", {"categories": list("ABCD")})
    yield fact("ECE", 2, "upper_division_electives", "EE",
               {"min_units": 12, "advisor_approval": True})
    yield fact("BME", 1, "prerequisite", "BISC 320L", {"all_of": ["CHEM 105bL"]})
    yield fact("BME", 2, "BMEL_period", "BME 404",
               {"fall_even": True, "replacement_labels": ["HBIO 408", "BME 504"],
                "replacement_eligibility": None})
    yield fact("BME", 2, "BMCE_panel_options", "BMCE",
               {"labels": ["BME 406", "BME 410L", "BME 430", "BME 459L"]})
    for name, count, options in AI_TRACKS:
        yield fact("AI", 3, "track_electives", name,
                   {"choose": count, "options": [code(c) for c in options.split()]})


REVIEWS = [
    ("CSGA", 1, "102 / Y1 spring + Y2 spring", "CSCI 103L and 201L printed as two units in this panel only."),
    ("CSBA", 1, "102 / Y4 spring", "No visible units for GE B. Never filled from the adjacent path."),
    ("CSBA", 2, "Senior design", "EE 459L in notes and CSCI 401 in the grid. No automatic substitution."),
    ("CECS", 3, "Computing Systems 102 / Y4 spring", "EE 354 reappears after EE 354L in Y2. Confirm both labels."),
    ("CECS", 4, "Computing Systems", "CSCI 401 names CSCI 310, absent as a fixed course on the corresponding grid."),
    ("ISE", 1, "Y2 fall", "CHEM 150aL in grid vs CHEM 105aL in science list."),
    ("BME", 2, "BMEL / Y2", "MATH 245 and PHYS 152L lack legible term alignment. Kept unplaced."),
    ("BME", 2, "BMEN / Analog", "BME 302 in grid vs BME 202 in track note."),
    ("BME", 2, "BMEL / Y4", "BME 415 prints four units here, two on some other panels."),
    ("AI", 3, "Computational Foundations and Applications", "CSCI 460 annotation lists EE 360 while the chart pairs CSCI 467 with EE 460."),
    ("CE_Structural_Construction", 1, "Civil", "Rendered first page duplicates the no-emphasis PDF. Counted once."),
]
