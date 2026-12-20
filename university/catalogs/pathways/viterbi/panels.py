"""Reviewed program links and handbook panel boundaries, using PDF page numbers."""
from __future__ import annotations

PDF = "https://viterbiundergrad.usc.edu/wp-content/uploads/2025/08/USC-Viterbi-Student-Undergraduate-Handbook.pdf"
RAW_SHA = "3b40e3283ac2896529153d717f259920d67b9b3ae829e8652ca478a6df708142"
CEE = "https://cee.usc.edu/academics/undergraduate-programs/civil-engineering/bsce-construction/"
CURRENT = "https://www.cs.usc.edu/academic-programs/undergrad/computer-science/"
PAGES = {
    22: "Aerospace Engineering",
    23: "Mechanical Engineering",
    25: "Astronautical Engineering",
    27: "Biomedical Engineering",
    30: "Chemical Engineering",
    33: "Civil Engineering, Building Science Emphasis",
    34: "Civil Engineering",
    36: "Environmental Engineering",
    37: "Civil Engineering, Environmental Engineering Emphasis",
    39: "Computer Science",
    41: "Computer Science Games",
    42: "Computer Science/Business Administration",
    44: "Computer Engineering and Computer Science",
    45: "Computer Engineering and Computer Science",
    48: "Electrical and Computer Engineering",
    51: "Industrial and Systems Engineering",
    52: "Artificial Intelligence for Business",
}
EMPHASES = {
    28: (27, ["Electrical Engineering", "Mechanical Engineering", "Molecular and Cellular Engineering"]),
    31: (30, ["Biological and Pharmaceutical Engineering", "Energy and Sustainability",
              "Petroleum and Subsurface Engineering", "Materials Engineering"]),
    35: (34, ["Construction Engineering and Management", "Structural Engineering", "Water Resources Engineering"]),
}
DOUBLE = {39, 41, 42, 44, 45}
TRACKS = {44: "Embedded Systems", 45: "Computing Systems"}
GRID_PAGES = sorted(set(PAGES) | set(EMPHASES))


def layout(page):
    """Each pair specifies (year, season) from visible headings. No duplicated base years."""
    def terms(year):
        return [(y, s) for y in range(year, 5) for s in ("fall", "spring")]

    if page in EMPHASES:
        base, names = EMPHASES[page]
        for index, label in enumerate(names, 1):
            periods = terms(3)
            if page == 28 and index == 1:
                periods = terms(2)
            if page == 28 and index == 2:
                # Only the left pair has a visible second-year Spring header. In the
                # right pair, the handbook leaves both header positions blank.
                periods = [(2, "spring"), (2, "spring"), (None, None), (None, None)] + periods
            yield f"{PAGES[base]}, {label} Emphasis (BS)", label, periods, None
    else:
        for i in range(2 if page in DOUBLE else 1):
            entry = ["103", "102"][i] if page in DOUBLE else None
            yield PAGES[page] + " (BS)", TRACKS.get(page), terms(1), entry


DETAILS = {
    "admission_context": {"pages": [39, 41, 42, 44],
                          "path_to_skip_102": {"AP_CS_A": [4, 5], "alternative": "pass_102_challenge"}},
    "CSCI": {"page": 40, "basic_science_choose_one_pair": [
                ["BISC 120L", "BISC 220"], ["BISC 121", "BISC 221"], ["CHEM 115a", "CHEM 115b"],
                ["CHEM 105a", "CHEM 105b"], ["PHYS 151", "PHYS 152"], ["PHYS 161", "PHYS 162"]],
             "technical_elective_units_min": 12, "technical_elective_courses_min": 3,
             "engineering_one_of": ["CSCI 401", "CSCI 404"]},
    "CSGA": {"page": 40, "games_capstone": ["CSCI 491AL", "CSCI 491BL"],
             "cs_elective_units_min": 8, "game_development_units": 16, "game_elective_units_min": 6},
    "CSBA": {"page": 43, "technical_elective_units": 8,
             "technical_elective_split": {"computer_science": 4, "business": 4},
             "business_units": 36, "cs_units": 32},
    "CECS": {"pages": [43, 45, 46], "declare_by_semester_start": 5,
             "embedded": {"advisor_unit": "Electrical and Computer Engineering", "design": "EE 459L"},
             "computing": {"advisor_unit": "Computer Science", "track_units": 24, "technical_elective_units": 8,
                           "two_of": ["EE 451", "EE 454", "EE 477"], "one_of": ["CSCI 401", "CSCI 404", "EE 459"]}},
    "EEE": {"page": 49, "areas": ["Computer Engineering", "Systems, Signals and Learning", "Circuits and Devices"],
            "upper_level_approved_units_min": 16, "capstone_one_of": ["EE 459L", "EE 496"]},
    "BME": {"page": 27, "BISC 320L": {"prerequisite": "CHEM 105bL"},
            "electrical_page": 28,
            "analog_sidebar": [["EE 338"], ["EE 348"], ["BME 202", "EE 447"]],
            "analog_third_conflict": {"grid": "BME 302", "sidebar": "BME 202"},
            "digital": [["EE 250"], ["EE 354"], ["EE 454", "EE 459", "EE 477"]],
            "molecular_panel": ["BME 406", "BME 410L", "BME 430", "BME 459L", "CHE 489"]},
    "AI_business": {"page": 52, "joint": ["Marshall", "Viterbi"], "administers": "Marshall",
                    "cannot_add_major_in": ["Business Administration", "Engineering"]},
    "web_cs": {"source": "current_cs", "edition": None, "degree_units_min": 128,
               "minimum_cumulative_gpa": 2.0, "minimum_grade": "C",
               "core": ["CSCI 102L", "CSCI 103L", "CSCI 170", "CSCI 104L", "CSCI 201L"],
               "single_retake_with_departmental_approval": True, "catalog_year_check_required": True},
}
