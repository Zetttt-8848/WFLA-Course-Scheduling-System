"""Manually checked fragments, not degree certification. All line references use the named source."""
from itertools import combinations, product

from ...verify import require
from .examples import FIRST, GENERAL, RIGHTS, SALC
from .menu import RELEASE
from .project import panels

CLIMATE = "Climate and Sustainable Growth"
GENDER = "Gender and Sexuality Studies"
QUARTER = ["Autumn", "Winter", "Spring", "Summer"]
CORE = {
    GENERAL: {"physical_science_review": [27, 41], "biology_review": [45, 53], "biology_min": 2,
              "biology_min_units": 200, "biology_year_one": {"line": 54, "typical": "Winter", "advanced": "Autumn"}},
    FIRST: {
        "humanities": {"line": 17, "first_quarter": True, "summer_transfer_exception": True},
        "physical_science": {"lines": [37, 38], "sequence": ["General Chemistry", "Physics"],
                             "required_not_necessarily_in_year_1": ["Mathematics", "Computer Science BS"],
                             "not_prescribed": ["Computer Science BA", "Statistics"]},
        "BIOS 10602": {"line": 47, "placement": "MATH 15300"},
        "biology": {"lines": [49, 50], "audience": ["Biological Sciences", "pre_health"],
                    "advanced_autumn": {"code": "BIOS 20234", "ap_biology": [4, 5],
                                        "chemistry_additional": True, "other_requirements_review": True},
                    "typical_winter_choices": ["BIOS 20153", "BIOS 20170"]},
        "ECON 20000": {"line": 55, "term": "Autumn 2026", "incoming_transfer_only": True,
                       "math_background_review": True},
        "CMSC 14100": {"line": 56, "any": [{"placement": "MATH 15100"}, {"completed": "MATH 13100"}],
                       "new_coder_first_quarter_advised_load": 3},
        "DATA 11800": {"line": 57, "new_coder_first_quarter_advised_load": 3, "deferral_option": True},
    },
}

FRAGMENTS = {
    "Anthropology": {"lines": [15, 27], "courses": 12, "units": 1200,
                     "theory": "ANTH 21107", "methods_any": ["ANTH 21420", "ANTH 28400", "ANTH 29500"],
                     "approved_alternative_possible": True, "other_required_any": ["ANTH 10100", "regular_200_level"],
                     "requirements_advised_by_year": 3, "anthropology_electives": 7, "additional_electives": 2},
    "Archaeology": {"lines": [15, 21], "reported_foundations": ["intro", "theory", "data_sets", "world"],
                    "shared_major_minor": True, "year": "Fall 2025"},
    "Biological Sciences": {"lines": [10, 16], "bs_beyond_ba_upper_level": 3, "research": "BIOS 28900",
                            "biology_research_honors_alternative": {"code": "BIOS 00296", "quarters": 2}},
    "Comparative Human Development": {"lines": [14, 15], "applies": "honors_only",
                                      "major_gpa_min": 3.5, "gpa_min": 3.25, "honors_paper": True,
                                      "required": [[3, "Spring", "CHDV 29800"], [4, "Autumn", "CHDV 29900"]]},
    "Computational and Applied Mathematics": {"lines": [18, 23], "related_computational_electives": 3,
                                              "excluded_sequence": "ECON 20000", "approval_review": True},
    "Creative Writing": {"lines": [17, 18], "standard_courses": 11, "intensive_courses": 14,
                         "intensive_thesis_year": 4, "intensive_required_for_honors": True,
                         "legacy_option_if_entered_through": "2025-26"},
    "English Language and Literature": {"lines": [18, 20], "standard_courses": 12, "intensive_courses": 14,
                                        "from_entry": "2025-26", "older_students_opt_in": True},
    "Fundamentals: Issues and Texts": {"lines": [23, 30], "courses": 13, "units": 1500,
                                       "junior_paper": "FNDL 29901", "senior_exam": "FNDL 29902"},
    GENDER: {"lines": [15, 49], "later_version_option_entries": [2023, 2024, 2025],
             "by_entry": [{"entries": [2023, 2024], "courses": 13, "lines": [20, 28]},
                          {"entries": [2025], "courses": 11, "lines": [30, 38]},
                          {"entries": [2026], "courses": 11, "lines": [40, 49],
                           "required": ["GNSE 19501", "GNSE 29501"], "first_by_year": 3,
                           "prior": {"GNSE 29501": ["GNSE 19501"]}, "capstone_typical_years": [3, 4],
                           "distribution": ["non_western", "historical"], "electives": 7,
                           "optional_two_elective_bundle": ["GNSE 29800", "GNSE 29900"],
                           "pass_fail_electives_max": 1}]},
    "Global Studies": {"lines": [9, 32], "intro_sequence": ["GLST 23101", "GLST 23102"],
                       "methods": 1, "within_one_track": 4, "electives": 3, "other_requirements_review": True,
                       "published_totals_by_block": [[18, 25, 1200], [26, 32, 1000]]},
    RIGHTS: {"lines": [77, 83], "published_courses": 12, "published_credits": 1100, "electives": 6,
             "within_stream": 4, "workshop_quarters": 2, "sample_workshop_not_split": True},
    "Philosophy": {"lines": [14, 32], "standard_min": 10, "intensive": 13,
                   "standard_history_pick": 2, "standard_history_options": [25000, 26000, 27000],
                   "standard_logic": 20100, "standard_fields_allowed": [[1, 2], [2, 1]], "standard_extra": 4},
    "Psychology": {"lines": [16, 18], "required": "PSYC 20200", "by_year": 3, "order_advisory": True,
                   "statistics_any": ["PSYC 20250", "STAT 22000"], "stat_ap_exclusion_from_class": 2019,
                   "ap_substitution_review": True},
    "Public Policy": {"lines": [49, 53], "graded": True,
                      "typical_calculus_pairs": [["MATH 13100", "MATH 13200"], ["MATH 15100", "MATH 15200"]],
                      "statistics_any": ["STAT 22000", "STAT 23400"], "new_statistics_option": "PBPL 21000",
                      "planned_from": "Spring 2027"},
    "Race, Diaspora, and Indigeneity": {"lines": [23, 27], "courses": 13, "critical": 3,
                                      "foundational_areas": 4, "electives": 4, "project_related": 2},
    "Sociology": {"line": 24, "advised_stages": [["introduction"], ["theory", "quantitative", "qualitative"],
                                                 ["logic"], ["ba_project"]],
                  "electives_any_stage": 4, "no_double_count": True},
    SALC: {"lines": [14, 30], "language_courses": 3, "other_courses": 6, "total_units": 1100,
           "civilization_pairs": [["SALC 20100", "SALC 20200"], ["SOSC 23004", "SOSC 23005"]],
           "language_level_min": 2,
           "civilization_sequence_core_overlap": False, "external_or_exam_language_credit": False},
    "Theater and Performance Studies": {"lines": [155, 168], "units": 1300, "electives": 11,
                                        "year_4": ["TAPS 29801", "TAPS 29802"]},
    "Visual Arts": {"lines": [16, 23], "courses": 12, "intro_any": ["ARTV 10100", "ARTV 10200", "ARTV 10300"],
                    "studio": 6, "electives": 2, "art_history": 1, "studio_project": 2},
    CLIMATE: {"lines": [280, 372], "tracks": {
        "science_communication": {"title_only": True, "required_line": 288, "pick": 3, "rows": [292, 297]},
        "science": {"pick": 4, "rows": [301, 310], "review_meng_prerequisites": True},
        "policy": {"pick": 4, "clusters": [[319, 323], [326, 332], [335, 343]], "free_mix": True},
        "finance": {"picks": [1, 1, 2], "blocks": [[348, 350], [352, 354], [356, 362]]}},
        "capstone_typical_year": 4, "seminar": "Autumn", "project_through": "Spring",
        "september_term_separate": True},
}


def climate_catalog(folder=RELEASE):
    table = next(r for r in panels(folder) if r["name"] == CLIMATE)
    return {r[0]: tuple(r[1]) for r in table["fields"] if r[1]}


def climate_choices(track, folder=RELEASE):
    """Emit four ordered rows. A slash pair or two codes in one listed row stay grouped."""
    rows = climate_catalog(folder)
    policy = FRAGMENTS[CLIMATE]["tracks"]
    require(track in policy and track != "science_communication", "coded tracks only")

    def block(a, b):
        return tuple(rows[n] for n in range(a, b+1))

    if track == "finance":
        a, b, c = (block(*bounds) for bounds in policy[track]["blocks"])
        # First two source lines are two labels for a single financial-accounting row.
        for left, middle, right in product((a[0] + a[1], a[2]), b, combinations(c, 2)):
            yield (left, middle, *right)
    elif track == "science":
        yield from combinations(block(*policy[track]["rows"]), 4)
    else:
        yield from combinations(sum((block(*x) for x in policy[track]["clusters"]), ()), 4)
