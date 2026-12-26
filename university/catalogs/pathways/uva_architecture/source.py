"""Extract declared minima and narrowly scoped conditions from public departmental guidance."""
from __future__ import annotations

import re
from ...model import read_rows
from ...verify import require


URLS = {
    "arch": "https://www.arch.virginia.edu/programs/architecture/undergraduate",
    "hist": "https://www.arch.virginia.edu/programs/architectural-history/undergraduate",
    "uep": "https://www.arch.virginia.edu/programs/urban-environmental-planning/undergraduate",
    "archmap": "https://www.arch.virginia.edu/sites/default/files/2023-12/UG-Pre-Professional-and-Design-Concentrations-Comparisons-REVISED-March-2019.pdf",
    "thesis": "https://www.arch.virginia.edu/sites/default/files/2023-12/BARH-Thesis-Guide-final-4-2021.pdf"
}
NAMES = {"arch": "Architecture", "hist": "Architectural History", "uep": "Urban and Environmental Planning"}
CREDITS = {"arch": 9, "hist": 8, "uep": 11}
CORE = {"arch": 21, "hist": 14, "uep": 25}
DATES = {"thesis": "2021-04", "archmap": "2019-03_filename"}


def read_index(path):
    entries = read_rows(path)
    require(len(entries) == len(URLS) and {k for k, _ in entries} == URLS.keys(), "missing source")
    pages = {}
    for key, doc in entries:
        require(doc["url"] == URLS[key], "source URL")
        pages[key] = {n: " ".join(t.split()) for n, _, t in doc["rows"]}
        require(len(pages[key]) == len(doc["rows"]), "duplicate line")
    return pages


def sources(pages, reviewed):
    for key, url in URLS.items():
        yield {"key": key, "url": url, "reviewed": reviewed, "document_date": DATES.get(key),
               "source_sha256": None, "reason": "public_index_no_original_bytes",
               "locator": NAMES.get(key, "pp.1–2" if key == "archmap" else "pp.2–3 and 6"),
               "lines": [min(pages[key]), max(pages[key])]}


def requirements(pages):
    rows = {}
    for key in NAMES:
        p, first = pages[key], CORE[key]
        m = re.search(r"(\d)-year undergraduate degree with a minimum of (\d+) credits", p[CREDITS[key]])
        require(m and "three School of Architecture departments" in p[first], "degree/core scope")
        require("spring semester of the first year" in p[first+1] and "intended major" in p[first+1],
                "major timing")
        rows[key] = {"title": p[1].lstrip("# "), "minimum_credits": int(m[2]), "years": int(m[1]),
                     "credit_line": CREDITS[key], "year_1": {"lines": [first, first+1],
                     "shared_core_departments": list(NAMES.values()), "choose_intended_major": "spring",
                     "core_grade_explicit_on_this_page": "C-" if "C- or higher" in p[first] else None}}
    program = pages["arch"][27]
    require("Each semester" in program and "studio (6 credits)" in program, "architecture load")
    historical = pages["archmap"]
    require("Second Year" in historical[2] and "minor or a second major" in historical[77], "old options")
    require("fall and spring of 3rd year" in historical[28] and "4th year" in historical[35], "studio years")
    rows["arch"].update(
        post_selection={"line": 27, "studio_units_each_term": 6, "other_core_and_electives": True},
        historical_options={"source": "archmap", "selection": {"lines": [1, 4], "year": 2, "season": "spring",
                             "stage": "end", "audience": "first_year_entrants"},
                            "shared_general_education_years": [3, 4], "shared_lines": [47, 48, 97, 99],
                            "pre_professional": {"lines": [27, 35], "foundation_studios": {
                                "year": 3, "seasons": ["fall", "spring"], "numbers": [4, 5], "units": 6},
                                "research_studio": {"units": 6, "reported_fall_years": [3, 4],
                                                    "independent_end": {"year": 4, "season": "spring"}},
                                "year3_fall_overlap_unresolved": True},
                            "design_thinking": {"lines": [77, 78, 82, 89], "require_one": ["minor", "second_major"],
                                "outside_school_preferred": True, "foundation": {"year": 3, "season": "fall"},
                                "studios": {"units": 6, "start": {"year": 3, "season": "spring"},
                                            "independent_end": {"year": 4, "season": "spring"}}}})
    p = pages["hist"]
    require("first semester of their second year" in p[16] and "recommended" in p[28], "history options")
    g = pages["thesis"]
    require("April 2021" in g[0] and "all Architectural History majors" in g[11] and
            "fall or spring semester of your fourth year" in g[12] and "ARH 4999" in g[17] and
            "three-credit, pass/fail" in g[17], "thesis guide")
    rows["hist"].update(
        concentration={"line": 16, "year": 2, "semester_of_year": 1, "by": "end",
                       "history": {"lines": [19, 22], "areas": ["americas", "asia", "europe", "mediterranean"],
                                   "approved_other_fields": ["preservation", "landscape_architecture", "art_history"]},
                       "preservation": {"lines": [25, 28], "internship_recommended": True,
                                        "other_units_with_approval": ["arts_sciences", "engineering"]}},
        thesis={"source": "thesis", "lines": [11, 17, 50, 53, 61, 135, 136],
                "course": "ARH 4999", "year": 4, "seasons": ["fall", "spring"], "choose": 1,
                "units": 3, "grading": "pass_fail", "prior_term_contact_adviser": True,
                "approval_required": True, "proposal_review": "before_or_at_start"})
    p = pages["uep"]
    require("2.0" in p[29] and "C-" in p[29] and "3.4" in p[34] and "fourth semester" in p[36],
            "planning threshold")
    rows["uep"].update(
        degree={"lines": [29, 30], "min_average": 2.0, "min_grade": "C-",
                "for": ["PLAN", "PLAC", "language_of_architecture"],
                "transfer_adviser_before_applying": True, "transfer_guide": {
                    "planning_courses_possible_years": 2, "other_prerequisites_required": True}},
        distinguished_major={"lines": [34, 37], "min_cumulative_gpa": 3.4, "min_major_gpa": 3.4,
                             "apply": {"year": 2, "season": "spring", "or_semester": 4},
                             "additional_credits": 0, "redirect_upper_level_electives": True,
                             "thesis_and_communication_plan": True, "guaranteed": False})
    return rows
