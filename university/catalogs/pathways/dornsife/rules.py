"""Selected footnotes. Apply only on the cited plan and page, never as actual section data."""
from ...verify import require


def notes(i, j, s):
    out = {}
    # The original table can show candidate placements in more than one semester.
    # Consult the cross-term rule before interpreting those rows as separate choices.
    if 42 <= i <= 51:
        require("must take one from BISC 193" in s, "introductory biology note")
        out["either_or_both"] = {"fall": ["BISC 193"], "spring": ["BISC 194"] +
                                 (["BISC 199"] if "BISC 194/199" in s else [])}
    if i in (77, 78):
        require("HBIO 120 may be taken" in s, "human biology note")
        out["single_with_two_positions"] = {"course": "HBIO 120", "year": 1, "seasons": ["Fall", "Spring"],
                                            "required_first_year_from": "Fall 2023"}
    if "may be substituted for the sequence PHYS 161L" in s:
        require(all(x in s for x in ("151L", "152L", "153L", "162L", "163L")), "substitution sequence")
        out["physics_substitution"] = {"shown": ["PHYS 161L", "PHYS 162L", "PHYS 163L"],
                                       "alternative": ["PHYS 151L", "PHYS 152L", "PHYS 153L"]}
        if "PHYS 161L (fall only)" in s:
            out["physics_substitution"]["shown_seasons"] = ["Fall", "Spring", "Fall"]
    if i in (63, 64):
        require("BUAD 310" in s and "MATH 408" in s, "statistics options")
        out["adjunct"] = True
        out["statistics_one"] = ["BUAD 310", "BUAD 312", "ECON 317", "EE 364", "MATH 208x", "MATH 407", "MATH 408"]
        if i == 63:
            out["conditional"] = {"if": "CSCI 103L", "requires": "CSCI 102L", "not_for": "TAC 265"}
        if i == 64 and j == 3:
            out["review_title_cell_difference"] = {"title": "TAC 116", "first_term": ["TAC 115", "TAC 116"]}
    if i == 8:
        require("Spring 2025" in s and "CLAS 465" in s, "classics frequency")
        out["alternate_spring"] = {"course": "CLAS 465", "last_reported": "Spring 2025"}
    if i == 13:
        out["ge_overlap_examples"] = {"A+H": ["AHIS 128"], "B": ["AHIS 127", "COLT 250"],
                                      "C+G": ["AMST 135", "AMST 140"], "C": ["ANTH 140"]}
    if i == 41:
        out["bioc_upper"] = {"units": 8, "subjects": ["BISC", "CHEM"], "number_range": [300, 499]}
    if i == 42:
        out["seminar_one"] = [{"course": "BISC 321", "season": "Spring"},
                              {"course": "BISC 461", "restricted_section": "biotechnology"}]
    if i == 47:
        out["mcdb_capstone_one"] = {"Fall": ["BISC 403", "BISC 444"], "Spring": ["BISC 435"]}
    if i == 54:
        out["lab_one"] = [{"course": "CHEM 332L", "season": "Spring"},
                          {"course": "CHEM 423L", "season": "Spring"}, {"course": "CHEM 465L"}]
        out["advanced_choose_two"] = [{"course": "CHEM 426", "season": "Fall"},
                                      {"course": "CHEM 453", "season": "Spring"},
                                      {"course": "CHEM 520ab"}, {"course": "CHEM 521"}]
    if i == 55:
        out["nano_choose_two"] = [["CHE 487", 4, "Fall"], ["CHEM 499", 2, "Spring"],
                                  ["CHEM 588", 2, "Spring"], ["CHEM 561", 4, "Spring"]]
    if i == 56:
        out["nano_take_four_units"] = [["CHEM 461", None], ["CHEM 488", None],
                                       ["CHEM 523", 2], ["CHEM 532", 2]]
    if i == 57:
        out["advanced_lab"] = [["CHEM 332L", 4, "Spring"], ["CHEM 423L", 4, "Spring"],
                               ["CHEM 462L", 4, "Spring"], ["CHEM 463L", 2, "Spring"], ["CHEM 467L", 2, "Fall"]]
    if i == 58:
        out["science_upper_numbers"] = [300, 499]
    if i == 62:
        out["statistics_one"] = ["HP 340L", "PSYC 274L", "QBIO 305", "MATH 208x", "MATH 307"]
    if i in (84, 85, 86, 87):
        require(("QBIO 310" in s) == (i in (85, 87)), "neuroscience statistics options")
        out["statistics_one"] = ["BUAD 310", "ECON 317", "HP 340L", "PSYC 274L", "QBIO 305",
                                 "MATH 208x", "MATH 307", "MATH 407"] + (["QBIO 310"] if i in (85, 87) else [])
    if "MATH 114xg" in s and "may be substituted for CHEM 105aL" in s:
        out["chem105aL_substitution"] = {"codes": ["CHEM 115aL", "MATH 114xg", "MATH 208x"],
                                         "other_unused_quantitative_stem_units": 4}
    if i in (96, 97):
        out["qbio310_recommended"] = {"substitute": "MATH 307", "substitute_season": "Fall"}
        if j == 1:
            require("CSCI 102 before attempting CSCI 103" in s, "computing route")
            out["before_csci103"] = ["CSCI 102", "challenge_exam", "AP_computer_science_A_credit"]
    if i == 100:
        out["optional_focus"] = {"courses_min": 3, "units": 12}
    if i == 103 or 120 <= i <= 124:
        require("400-level course" in s, "capstone note")
        out["capstone_options"] = ["400_level_with_term_paper", "internship", "poster"]
    if i in (108, 109):
        out["replacement"] = {"new": [["SSCI 315", 4]], "old": [["SSCI 313", 2], ["SSCI 314", 2]]}
    if i == 113:
        out["replacement"] = {"new": [["SSCI 202", None]], "old": [["SSCI 401", None]]}
    return out
