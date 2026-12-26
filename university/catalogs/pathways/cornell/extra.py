"""Program-specific manual facts when the catalog table alone does not encode the requirement."""
from .parse import ROOT, ALT

GRADUATE = {
    "url": ROOT + "business-analytics-bana-ms/", "locator": "Program Description",
    "status": "excluded_graduate", "degree": "MS", "online_credits": "26.5", "residential_credits": "3.5",
}
# Dates are absent in these sections. These facts apply only to the corresponding list, not to a cohort.
SPECIFIC = {
    "africana-studies-ba": {
        "min_credits": 36, "department": "ASRC", "min_courses": 10, "grade_floor": "C",
        "core": ["ASRC 1500"], "category_courses_2000_and_up": 3,
        "focus_courses_3000": 4, "seminars_4000_and_up": 2},
    "american-studies-ba": {
        "courses": 12, "credits_each": [3, 4], "min_credits": 42, "max_per_discipline": 6, "grade_floor": "C"},
    "french-ba": {
        "courses": 8, "min_credits_each": 3, "min_level": "FREN 2095", "grade_floor": "B-", "su_allowed": False,
        "specific_unless_equivalent": "FREN 2310", "min_at_4000": 1, "max_french_in_english": 2},
    "history-architecture-urban-development-bs-haud": {
        "total_academic_credits": 120, "elective_credits": [15, 27]},
    "independent-major": {"primary_area_min_credits": 32, "secondary_area_min_credits": 16},
    "interdisciplinary-studies-bs": {
        "oral_communication_courses": 1, "calculus_or_statistics_courses": 1,
        "focus_courses_1100_to_2999": 3, "focus_min_courses_3000_or_above": 5,
        "focus_max_INFO_credits": 6},
    "italian-ba": {
        "courses": 8, "grade_floor": "B-", "su_allowed": False, "max_elsewhere": 3,
        "requirements_or_equivalent": [["ITAL 2202"], ["ITAL 2900", "ITAL 2204"], ["ITAL 2203"]],
        "both_middle_options_count_toward_eight": True, "min_electives_2000_or_above": 5,
        "min_elective_credits_each": 3, "published_season": {"ITAL 2900": "spring", "ITAL 2203": "fall"}},
    "near-eastern-studies-ba": {
        "min_credits": 30, "core": ["NES 4560"], "letter_only": True, "grade_floor": "B-",
        "double_count_allowed": False, "published_season": {"NES 4560": "spring"},
        "cannot_use_core_for_temporal_breadth": True},
    "religious-studies-ba": {
        "courses": 10, "min_credit_hours": 30, "areas": 3, "min_at_4000_or_above": 2,
        "area_2_min_courses": 3, "area_3_min_courses": 4},
}


def details():
    for key, item in SPECIFIC.items():
        prefix = ALT if key == "religious-studies-ba" else ROOT
        yield {"directory": ROOT + key + "/", "url": prefix + key + "/", "locator": "Program Requirements",
               "term": None, "partial": True, "facts": item}
