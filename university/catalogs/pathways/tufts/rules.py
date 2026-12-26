"""Selected, manually reviewed requirement fragments with contemporaneous source anchors.

Incomplete clauses are intentionally explicit. These facts must not be used as a degree audit.
"""
from ...verify import require
from .profiles import labels, text
from .plans import examples, seasonal


def courses(subject, *nums):
    return [f"{subject} {n}" for n in nums]


def bulletin():
    return {
        "liberal_arts": {"refs": [450, 453, 455], "edition": "2026-27", "degrees": ["BA", "BS"],
                         "semesters_full_time": 8, "shu": 120, "gpa_min": 1.67,
                         "field_or_internship_max": {"courses": 2, "shu": 8}, "online_shu_max": 15,
                         "major_min": {"courses": 10, "shu": 30}, "shared_courses_per_pair_max": 5,
                         "exception_foreign_language_above_year3_shared_shu_pct_max": 80,
                         "departments_may_tighten": True},
        "engineering": {"refs": [451, 455], "edition": "2026-27", "based_on_entry_year": True,
                        "shu_min": 120, "attribute_shu_min": {
                            "engineering_or_computing": 30, "math_or_natural_sciences": 30, "hass": 24,
                            "hass_humanities": 3, "hass_social_sciences": 3},
                        "eac_abet_only_engineering_topics_shu_min": 45,
                        "one_per_group": [["ENG 1", "ENG 3"], ["EN 1"], ["EN 3"], ["ES 2", "CS 10"]],
                        "additional_major": {"consent": True, "declare_semesters_before_graduation_min": 2,
                                             "shared_shu_pct_max": 50},
                        "check_entry_sheet_for_EN_3": True},
        "bfa": {"refs": [369, 452, 455], "edition": "2026-27", "single": {
            "full_time_residence": 8, "credits": 120, "studio": 76, "other": 44, "nonstudio_online_max": 2,
            "online_exemption": ["Fall 2020", "Summer 2022"]}, "plus_ba_or_bs": {
                "residence_semesters_min": 8, "studio_min": 76, "other_min": 85,
                "studio_courses": {"intro_by_end_year1": 3, "intermediate_by_end_term6": 3,
                                   "advanced_in_last_3_terms": 3}}},
        "joint": {"refs": [19, 22], "BED_with_engineering_major": True, "BES_with_liberal_arts_major": True,
                  "courses_each": 10, "letter_grade_required": True, "shu_each": 30, "shared_shu_pct_max": 50},
        "ilcs": {"refs": [*range(239, 246), 456], "from": "Fall 2024", "major_families": 1,
                 "single_language_refs": [239, 240, 242, 243, 244, 245], "comparative_ref": 241,
                 "comparative_requires_nonenglish_level": 122, "comparative_proficiency_courses_count": False,
                 "legacy_majors_for_entry_up_to": "Fall 2023",
                 "legacy_languages": ["Arabic", "Chinese", "German", "Japanese", "Russian"]},
    }


def economics(quant):
    common = ["MATH 166", "ES 56", "EE 24", "EE 104", "EC 201"]
    x = {"refs": [138 if quant else 132], "courses": 12 if quant else 10,
         "letter_grade_required": True, "math_core_electives_min_grade": "C-",
         "entry_one_or_equivalent": ["EC 5", "EC 8"], "math_waiver_possible": True,
         "electives": {"count": 4 if quant else 5, "min_number": 20, "at_least_100": 3,
                       "upper_seminar_min": 1, "restricted_quant_prereq_min": 1 if quant else None},
         "recommended_start_year": {"principles_and_math": 1, "theory": 2}}
    if quant:
        return {**x, "math": ["MATH 32", "MATH 34"], "check_substitution": ["MATH 39", "MATH 44"],
                "one_per_core_group": [["EC 11"], ["EC 16", "EC 203"], ["EC 18", "EC 205"],
                                       ["EC 107", "EC 202"], ["MATH 70", "MATH 72"]],
                "plus_one_statistics": {"class_2024_to_2026": ["EC 13", "EC 14", *common],
                                        "class_2027_onward": ["EC 14", *common]},
                "precedence_between_core_groups_one_based": [[1, 2], [2, 3]],
                "core_elective_overlap": False}
    return {**x, "math_or_higher_approved": "MATH 32", "one_per_core_group": [
        ["EC 11"], ["EC 12", "EC 18"], ["EC 13", "EC 14", *common], ["EC 15", "EC 107", "EC 202"]]}


def computing():
    return {
        "cs_as": {"refs": [110], "degree": ["BA", "BS"], "grade_min": "C-", "cs_count": 8, "math_count": 2,
                  "cs_one_per_group": [["CS 15"], ["CS 40"], ["CS 80", "CS 105"], ["CS 160"], ["CS 170"]],
                  "three_more_cs_above": 15, "math_one_per_group": [["MATH 70", "MATH 72"],
                                                                   ["CS 61", "MATH 61", "MATH 65"]],
                  "at_most_one_of_each": [courses("CS", 80, 105), courses("CS", 93, 94, 193, 194),
                                          ["CS 61", "MATH 61", "MATH 65"]]},
        "cs_eng": {"refs": [111, 451], "shu": 120, "cs_count_conflict": [14, 15], "requires_sheet": True,
                   "en3_from_class": 2030, "placement_exam_may_skip": "CS 10",
                   "strong_cpp_with_consent_may_start": "CS 15", "cs11_prereq_substitute": "ES 2",
                   "core_one_per_group": [["CS 61", "MATH 61", "MATH 65"], ["CS 40"], ["CS 105"],
                                          ["CS 160"], ["CS 170"]], "senior_capstone": ["CS 97", "CS 98"],
                   "alternate_team_project_with_approval": True, "elective_exclude": ["CS 99"],
                   "elective_limits_shu": {"research_or_independent": 3, "thesis": 4}},
        "bsds": {"refs": [119], "courses": 38, "math_science_count": 11, "hass_count": 8, "hass_shu": 24,
                 "discipline_breadth": {"courses": 3, "credits_min": 9, "approval": True},
                 "engineering_one_per_group": [["intro_engineering"], ["ES 2", "CS 11"]],
                 "major_count": 14, "major_one_per_group": [["CS 11"], ["CS 15"], ["CS 30", "CS 40"], ["CS 135"],
                     ["CS 136", "CS 160", "MATH 123", "MATH 125", "MATH 126"]],
                 "senior_capstone": ["DS 97", "DS 98"], "elective_count": 7, "above_100_min": 3,
                 "illustrative_groups_one_each": {
                     "A": courses("CS", 51, 112, 114, 115, 116, 117, 118, 119, 120, 122, 123, 151),
                     "B": courses("CS", 52, 136, 137, 138, 141, 142, 143, 152, 166, 167, 169, 171, 175, 177, 178),
                     "C": courses("CS", 131, 153, 160, 168) + courses("MATH", 123, 125, 126)
                     + courses("EE", 127, 130, 133, 140, 159)},
                 "two_additional_from_ABC_or": courses("MATH", 51, 63, 87, 153, 155, 156) + ["ME 150", "CEE 187"],
                 "review_unallocated_electives": 2, "review_possible_cs11_overlap": True},
    }


def math(applied):
    early = {"must": courses("MATH", 42, 70, 135, 145), "one": courses("MATH", 136, 146),
             "additional_100_level": 2, "electives": 3, "related_with_approval_max": 2}
    seq = [courses("MATH", a, a + 1) for a in (125, 155, 165)]
    old_app = {"take_pair": seq, "one_from_other_pairs": True, "electives": 2,
               "elective_math_floor": 61, "allow_outside_with_approval": True}
    variants = [
        {"entry": "before_Fall_2023", "courses": 13 if applied else 10,
         "rules": {**old_app, "must": courses("MATH", 42, 51, 70, 87, 133, 135, 136),
                   "math51_waiver_for": "MATH 153", "one": courses("MATH", 145, 61, 181)
                   + courses("CS", 61, 15, 163)} if applied else early},
        {"entry": ["Fall 2023", "Fall 2024"], "courses": 13 if applied else 11,
         "rules": {**old_app, "must": courses("MATH", 42, 65, 70, 87, 133, 135, 136),
                   "one": courses("MATH", 51, 153)} if applied else {
                       **early, "transition_one": courses("MATH", 61, 63, 65, 87, 123, 133, 155, 171)}},
        {"entry": "from_Fall_2025", "courses": 14 if applied else 10,
         "rules": {"must": courses("MATH", 42, 70, 65, 87, 135), "one": courses("MATH", 51, 153),
                   "pick_two": courses("MATH", 125, 126, 155, 165), "not_both": ["MATH 125", "MATH 126"],
                   "additional": 4, "math_ranges": [[120, 129], [130, 139], [150, 159], [160, 169]],
                   "approved_topics": "MATH 190", "electives": 2, "one_outside_application": True} if applied else {
                       "must": courses("MATH", 42, 70), "one": courses("MATH", 63, 65),
                       "pick_two_first_and_one_corresponding_second": [
                           courses("MATH", a, a + 1) for a in (135, 145, 165)],
                       "additional_120_or_above": 2, "electives": 2}},
    ]
    return {"refs": [260 if applied else 261], "beyond": "MATH 34", "later_set_allowed": True, "variants": variants}


def chemistry(get):
    ib = {"refs": [10], "edition": "Fall 2025", "courses_plus_labs": 17, "no_pass_fail": True,
          "exclude_minor": "Chemistry", "physical_choice": ["CHEM 31", "CHEM 35"],
          "physical_recommended": "CHEM 35",
          "lab_after_May_2024": {"graded_semesters_min": 1, "routes": [
              {"take": ["CHEM 43", "CHEM 45"], "other": "approved_experiential"},
              {"take": ["CHEM 41"], "other": "molecular_biology_lab_required",
               "listed": ["BIO 50", "BIO 52", "BIO 54", "CHBE 163", "CHBE 168"],
               "graded_biology_research": ["BIO 193", "BIO 194", "BIO 199"],
               "chemistry_research": {"min_number": 82, "biology_component": True, "petition": True}}]},
          "one_elective_current": ["CHEM 157", "CHEM 176", "BIO 156", "BIO 191", "MATH 34"],
          "concurrent_from_class_2027": ["BIO 13", "BIO 15"], "add_both_to_cart": "liberal_arts",
          "before": [
              {"needs": [["BIO 13"], ["BIO 15"]], "targets": ["BIO 41"]},
              {"needs": [["BIO 41"]], "targets": ["BIO 105"]},
              {"needs": [["CHEM 1", "CHEM 11"]], "targets": ["CHEM 2", "CHEM 12"]},
              {"needs": [["CHEM 2", "CHEM 12"]], "targets": courses("CHEM", 51, 43, 45, 41)},
              {"needs": [["CHEM 51"]], "targets": ["CHEM 171"]},
              {"needs": [["CHEM 171"]], "targets": ["CHEM 172"]},
              {"needs": [["CHEM 2", "CHEM 12"], ["MATH 32"], ["PHYS 1", "PHYS 11"]],
               "targets": ["CHEM 35"], "source": "planning"},
              {"needs": [["CHEM 2", "CHEM 12"], ["MATH 34"], ["PHYS 1", "PHYS 11"]],
               "targets": ["CHEM 31"], "source": "planning"}],
          "conflicting_timing": {"for": "CHEM 31", "requires": "PHYS 2", "footnote": "before",
                                 "planning": "before_or_same"},
          "typical_spring_time_conflict": ["BIO 41", "CHEM 12"], "typical_offerings": seasonal(get)}
    return {"biochemistry": ib,
            "chemistry": {"refs": [47, 55], "standard": {"foundation": 6, "core": 7, "upper": 4,
                          "upper_related_substitutes_max": 2},
                          "acs": {"foundation": 6, "core_with_labs": [[31, 33], [32, 34], [41], [51, 53],
                                  [52, 54], [61, 63], [171]], "one_additional_prereq_in": [32, 41, 52, 61, 171],
                                  "research_one_pair": [[81, 82], [195, 199]], "subject": "CHEM"}}}


def environment(get):
    tracks = []
    for r in range(510, 515):
        b = get(r)
        s = text(b).split("general requirements")[-1]
        require("Four elective courses" in s and "Five courses" in s, "environmental track")
        tracks.append({"ref": r, "track": r - 509, "labels_in_text": labels(s),
                       "co_major_distribution": ([2, 3] if r == 514 else [1, 1, 3]),
                       "co_major_categories": (["foundation", "elective"] if r == 514 else
                                               ["intro", "methods", "elective"]),
                       "applied_optional_intro_max": 1 if r in (511, 513) else None,
                       "applied_optional_foundation_max": 1 if r == 514 else None,
                       "review_two_departments_and_one_seminar": r in (510, 511, 513)})
    return {"refs": [196, 197, *range(510, 515), *range(520, 524)],
            "both": {"approved_internship": "ENV 99", "hours_min": 100, "minor_overlap_max": 2,
                     "core": {"required": "ENV 1", "science_take_two_active_list": [
                         "BIO 7", "ECS 3", "ENV 6", "ES 25"], "bio7_substitutes": {"environment_ap": 5, "ib": 7},
                         "accepted_discontinued": ["CHEM 8"], "policy": "ENV 135", "economics_one": ["EC 8", "EC 30"],
                         "before_ec30": "EC 5"}},
            "applied": {"ref": 196, "courses": 15, "core": 5, "skills": 5, "track": 4, "project_or_equivalent": 1,
                        "major_overlap_max": 5, "abroad_approved_max": 4, "additional_discontinued": "EOS 2"},
            "co_major": {"ref": 197, "requires_other_major": True, "core": 5, "track": 5, "major_overlap_max": 3,
                         "abroad_approved_max": 2, "additional_discontinued_as_printed": "ECS 2"},
            "tracks": tracks, "track5_earlier_option_through_graduation_year": 2028,
            "track3": {"applied_practice_application": [[1, 3], [2, 2]], "co_major_practice_application": [1, 2]},
            "examples_no_dates": list(examples(get))}


def load_policy(get):
    for r, snippet in [(450, "21 total semester hours"), (451, "above 21 credits"),
                       (453, "17 credits of Tufts summer")]:
        require(snippet in text(get(r)), "new overload policy")
    expected, minimum, progress = [], [], []
    for r, idx, n in [(450, 1, 8), (451, 0, 4)]:
        table = get(r).xpath(".//table")[idx]
        rows = table.xpath(".//tr")
        require(len(rows) == n + 1, "semester progression table")
        for row in rows[1:]:
            a, b = [int(text(c)) for c in row.xpath("./td|./th")[-2:]]
            if r == 450:
                expected.append(a)
                minimum.append(b)
            else:
                progress.extend([a, b])
    return {"refs": [450, 451, 453, 455], "edition": "2026-27",
            "as_ba_bs": {"usual_limit": 18, "first_day_automatic_limit_by_standing": {
                "sophomore": 19, "junior": 20, "senior": 21},
                "conditions": {"sophomore_plus_or_transfer_after_first_semester": True,
                               "no_warning_or_probation": True, "no_outstanding_incompletes": True,
                               "prior_term_completed_shu_min": 16},
                "expected_cumulative": expected, "minimum_cumulative": minimum},
            "engineering": {"first_year_limit": 18, "later_limit": 21,
                            "later_petition_window": ["class_start", "day_before_add_deadline"],
                            "progress_cumulative": progress},
            "winter_max": 4, "tufts_summer_12_week_max": 17}


def build(get):
    for ref, markers in {455: ["2026-2027"], 10: ["Effective Fall 2025", "Chem 2/12", "Bio 13 and 15"],
                         87: ["Fall 2026 and Beyond", "ARCH 116", "Fall 2024"],
                         110: ["80 or 105", "70 or 72", "61 or 65"], 111: ["14 CS courses", "15 CS courses"],
                         119: ["38 courses", "Those seven courses"], 132: ["10 courses"],
                         138: ["12 courses", "2027", "Economics 203"], 196: ["ENV 99"], 197: ["ENV 99"],
                         260: ["14 courses"], 261: ["eleven courses"], 456: ["Fall 2024"]}.items():
        require(all(m in text(get(ref)) for m in markers), f"check {ref}")
    return {**bulletin(), **computing(), **chemistry(get), "credit_load": load_policy(get),
            "economics": economics(False),
            "quantitative_economics": economics(True), "mathematics": math(False),
            "applied_mathematics": math(True), "environment": environment(get),
            "architectural_studies": {"refs": [222], "degree": "BA", "recommended_windows": [
                {"years": [1, 2], "course": "HAA 08"}, {"years": [2, 4], "course": "HAA 96"},
                {"years": [4, 4], "one_group": [["HAA 98"], ["HAA 199A", "HAA 199B"]]}]},
            "archaeology": {"refs": [87], "courses": 11, "prior_entry_can_choose_new": True,
                            "earth_group_by_course_term": {"before_Fall_2024_with_lab": ["EOS 2"],
                                                          "from_Fall_2024": ["ECS 1", "ECS 2"]},
                            "before_Fall_2026": {"other_core_one_per_group": [
                                ["ANTH 39", "ANTH 20", "ANTH 27"], ["ARCH 27"], ["ARCH 30"]],
                                "electives": {"history": 2, "natural_science": 2, "archaeology": 3}},
                            "from_Fall_2026": {"other_core_one_per_group": [
                                ["ARCH 26", "ARCH 27", "ARCH 28"], ["ARCH 30", "ARCH 31"], ["ARCH 116"]],
                                "electives": {"archaeology": 3, "history_min": 1, "methods_min": 1,
                                              "extra_history_or_methods": 1, "capstone": 1},
                                "capstone_one": [{"seminar_paper_min_words": 6000,
                                                  "listed": courses("ARCH", 51, 52, 126, 163, 164, 167, 168, 184, 185, 191)},
                                                 {"course": "ARCH 193", "semesters": 2},
                                                 {"course": "ARCH 194", "semesters": 2, "advisor_approval": True}]}},
            "international_relations": {"refs": [257, 3400, 3410], "core": ["PS 61", ["EC 5", "EC 8"],
                    "international_economics", "history", "critical_theories"], "concentrations": [1, 2, 3, 4, 5],
                    "concentration_count": 1, "courses_by_curriculum_unresolved": [6, 7],
                    "additional_concentration_options_class_2027_2028": ["1A", "1B", "1C", "1D", "1E", "6"],
                    "other_language_semesters_or_equivalent": 8}}
