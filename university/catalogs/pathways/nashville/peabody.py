"""Reviewed line coordinates in the 2025–26 undergraduate catalog, PDF pages 230–252."""
from __future__ import annotations

import re

from ...verify import require

NAMES = {"hod": "Human and Organizational Development", "cd": "Child Development",
         "cst": "Child Studies", "cgs": "Cognitive Studies", "ls": "Language Sciences",
         "sped": "Special Education (B.S.)", "elem": "Elementary Education", "sec": "Secondary Education"}
LABEL = re.compile(r"\b(PSY-PC|EDUC/SPED|HODC/H|[A-Z]{2,6}) ([1-9]\d{3}[A-Z]?|XXXX)\b")
# Each tuple holds group label, stated hours or None, selection semantics, one or
# more (1-based page, first line, last line) inclusive. Positions include empty lines.
GROUPS = {
    "hod": [
        ("professional", 15, "core", (231, 28, 32)),
        ("individual", None, "choose_two", (232, 3, 18)),
        ("organization", None, "choose_two", (232, 20, 33)),
        ("community", None, "choose_two", (233, 4, 25)),
        ("design_and_capstone", [12, 15], "total_review", (233, 29, 33))],
    "cd": [
        ("development", None, "core", (237, 18, 18), (237, 21, 22)),
        ("cognition", None, "one_of", (237, 19, 20)),
        ("age", None, "one_of", (237, 23, 24)),
        ("methods", None, "choose_two", (237, 27, 32)),
        ("elective", 9, "additional_menu", (238, 3, 20))],
    "cst": [
        ("development", 9, "menu", (239, 21, 26)),
        ("learning", 3, "menu", (239, 29, 32)),
        ("methods", 3, "menu", (239, 35, 38), (240, 1, 1)),
        ("families", 6, "menu", (240, 4, 12)),
        ("language", 6, "menu", (240, 15, 28)),
        ("elective", 9, "additional_menu", (240, 37, 37), (241, 1, 20))],
    "cgs": [
        ("core", 12, "core", (242, 34, 36), (242, 38, 38)),
        ("methods", 6, "menu", (243, 1, 19)),
        ("elective", 15, "additional_menu", (243, 28, 37), (244, 1, 4))],
    "ls": [
        ("core", 9, "choose_three", (244, 36, 39)),
        ("seminar", 3, "one_of", (245, 2, 2)),
        ("design", 3, "one_of", (245, 5, 6)),
        ("methods", 6, "examples", (245, 9, 13)),
        ("elective", 12, "examples", (245, 21, 29))],
    "sped": [
        ("core", None, "core", (247, 1, 1), (247, 5, 8)),
        ("severe", None, "track", (247, 11, 21)),
        ("high", None, "track_conditional", (247, 30, 36), (248, 2, 6))],
    "elem": [
        ("foundation", 9, "core", (249, 26, 28)),
        ("pedagogy", 20, "core", (249, 31, 38)),
        ("practicum", 9, "core", (250, 1, 3)),
        ("teaching", 12, "core", (250, 6, 7))],
    "sec": [
        ("foundation", None, "core", (251, 4, 8)),
        ("field", None, "core", (251, 11, 14)),
        ("english", None, "track", (251, 18, 22)),
        ("mathematics", None, "track", (251, 25, 28)),
        ("science", None, "track", (251, 31, 34)),
        ("social_studies", None, "track", (252, 1, 4))],
}
PAGES = {"hod": [230, 235], "cd": [236, 238], "cst": [238, 241], "cgs": [241, 244],
         "ls": [244, 245], "sped": [246, 248], "elem": [248, 250], "sec": [250, 252]}


def expand(subject, nums):
    return [subject+" "+s for s in nums.split()]


HONORS = expand("PSY-PC", "3980 3981 4998 4999")+expand("PSY", "3980 3981 4998 4999")
SHORTHAND = {
    (237, 32): ("research_cap_3", expand("PSY-PC", "3860 3980 3981 4998 4999")+expand("PSY", "3840 3980 4998 4999")),
    (238, 15): ("honors", ["PSY-PC 3980"]+expand("PSY", "3980 3981 4998 4999")),
    (241, 18): ("honors", HONORS),
    (242, 34): ("one_of", expand("PSY-PC", "1205 1207")),
    (243, 1): ("list", expand("ANTH", "1301 2211")),
    (243, 4): ("one_of", expand("CS", "1104 2212")),
    (243, 9): ("list", expand("PHIL", "1003 3003 3616")),
    (243, 10): ("list", expand("PSY-PC", "2120 3722 3724")),
    (243, 15): ("honors_cap_3", HONORS),
    (244, 2): ("honors", HONORS),
    (245, 13): ("slash_review", expand("PSY-PC", "3850 3860")+expand("PSY", "3890 3891")),
    (247, 8): ("one_of", expand("SPED", "4954 4951")),
    (249, 26): ("slash_review", expand("EDUC", "1220 1227")),
    (251, 13): ("by_track", [k+" 3371" for k in ("ENED", "MTED", "SCED", "SSED")]),
}
EXCLUDE = {"cd": (237, 36, ["PSY 1200", "PSY 2100"]+expand("PSY-PC", "1205 1207 1250 2110 3870")),
           "cst": (240, 32, ["PSY 1200", "PSY-PC 2100"]+expand("PSY-PC", "1205 1207 1250 2110 3870")),
           "cgs": (243, 23, expand("PSY-PC", "1250 2110 3870")+["PSY 1200", "PSY 2100"]),
           "ls": (245, 15, ["PSY 1200", "PSY 2100"]+expand("PSY-PC", "1205 1207 1250 2110 3870"))}


def row(s, page, i):
    x = {"page": page, "line": i, "asterisk": "*" in s}
    if units := re.search(r"\[(\d+)(?:-(\d+))?\]", s):
        x["units"] = [int(units[1]), int(units[2] or units[1])]
    if (page, i) == (233, 30):
        x["units_by_term"] = {"summer": 3, "fall": 6, "spring": 6}
    if (page, i) in SHORTHAND:
        mode, codes = SHORTHAND[page, i]
        require(all(k.split()[1] in s for k in codes), f"shorthand {page}/{i}")
        return {**x, "mode": mode, "codes": codes}
    codes = [m[0] for m in LABEL.finditer(s)]
    require(codes and (LABEL.match(s) or s.startswith("or ")), f"no course at {page}/{i}")
    if "/" in codes[0] or "XXXX" in codes[0]:
        return {**x, "mode": "unresolved_label", "codes": [], "labels": codes}
    mode = ("one_of" if " or " in s.lower() else "multiple_labels") if len(codes) > 1 else "named"
    return {**x, "mode": mode, "codes": codes}


def rules():
    return {
        "hod": {
            "degree_min_review": {"page": 230, "line": 20, "printed": 12, "reason": "below_major_minimum"},
            "major_hours": [45, 48], "domain_hours": 18, "domain_substitution_cap": 2,
            "count_substitution": ["HOD 2501"], "no_double_count": ["business_minor"],
            "capstone": {"page": 230, "years": [3, 4], "major_and_office_approval": True,
                         "prior": expand("HOD", "4949 1250 1300 2100 2500 2700"),
                         "additional_prior_if_entered_before_summer_2023": ["HOD 2400"],
                         "design_seasons_to_capstone": {"fall": ["spring"], "spring": ["summer", "fall"]},
                         "coenroll": expand("HOD", "4950 4951 4952 4953"), "pass_fail": ["HOD 4950"],
                         "excluding_design_computed_hours": [12, 15], "including_design_computed_hours": [15, 18],
                         "review": "reported_total_does_not_add_design_separately"},
            "double_major": {"pages": [234, 235], "unique_hours_for_peabody_second_major": 21,
                             "max_shared": {"cd": 9, "cst": 15},
                             "cgs_review": "heading_cgs_but_text_mentions_cst_max12",
                             "hod_must_be_second_with": ["early_childhood", "elem", "sped"]}},
        "cd": {"major_hours": 30, "core_hours": 21, "elective_min_hours": 9},
        "cst": {"major_hours": 36, "hour_source": "p234_and_area_sum",
                "review": ["p240_excludes_psy_pc_2100_as_printed", "p241_hod_3232_as_printed"]},
        "cgs": {"major_hours": 33, "methods_may_cover_general_education": True},
        "ls": {"major_hours": 33, "methods_elective_lists_open": True},
        "sped": {"licensure_tracks": {"severe": ["K-12"], "high": ["K-8", "6-12"]},
                 "electives_or_second_major": {"severe": 22, "high": 25}},
        "elem": {"grades": "K-5", "approved_second_major": True},
        "sec": {"grades": "6-12", "endorsement_subject_major_hours": [31, 40],
                "at_least_one_field": True, "methods_per_endorsement": True, "licensure_rules": "entry_year"},
    }


def build(catalog):
    pages = {n: [" ".join(s.split()) for s in catalog[n-1].get_text().splitlines()] for n in range(230, 253)}
    for k, specs in GROUPS.items():
        groups = []
        for name, units, selection, *where in specs:
            values = [row(pages[n][i-1], n, i) for n, a, b in where for i in range(a, b+1)]
            groups.append({"area": name, "hours": units, "selection": selection, "rows": values})
        record = {"key": k, "pages": PAGES[k], "major": NAMES[k], "edition": "2025-26",
                  "degree_min_hours": None if k == "hod" else 120,
                  "gen_ed_min_hours": 40 if k == "cst" else 31, "groups": groups, **rules()[k]}
        if k in EXCLUDE:
            n, i, codes = EXCLUDE[k]
            record["psychology_electives"] = {"page": n, "line": i, "except": codes, "other_approval_possible": k != "ls",
                                              "proposed": k == "ls"}
            if k != "ls":
                record["psychology_electives"].update(no_reuse=True, research_experiential_max=6)
        yield record
