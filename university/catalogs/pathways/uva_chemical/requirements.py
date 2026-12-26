"""Extract two independent CHE prerequisite editions. Cohorts are not interchangeable."""
from __future__ import annotations

import re

from ...verify import require
from .source import CODE

PAPER_ROWS = (56, 57, 58, 59, 60, 61, 62, 63, 64, 68, 69, 71, 72, 74, 75, 77, 78, 80, 81, 82, 83, 84)
# Number of flattened codes in a prior-credit column before the co-registration column.
# All other printed cells are prerequisites. Lines with no prior-credit field have offset 0.
CO_COLUMN = {56: 0, 58: 2, 61: 2, 64: 6, 68: 3, 75: 0, 81: 2, 82: 2}


def _groups(s):
    s = re.sub(r"(?:instructor )?permission", "permission", s, flags=re.I)
    s = s.replace("an introductory course in cell and molecular biology", "intro_cell_molecular")
    s = s.replace("4th year or higher CHE or BME standing", "year4plus_chem_or_bme")
    return [part.strip().split(" or ") for part in s.split(";") if part.strip()]


def _rule(lines, prior, co):
    rule = {"lines": lines, "before": _groups(prior), "co": _groups(co)}
    for clause in rule["before"]+rule["co"]:
        for value in clause:
            require(CODE.fullmatch(value) or value in {"permission", "intro_cell_molecular", "year4plus_chem_or_bme"},
                    f"review prerequisite syntax {value}")
    return rule


def web_prerequisites(page):
    rules = {}
    current = None
    fields = {}
    for n in range(152, 221):
        if n not in page:
            continue
        text = page[n]
        if m := re.match(r"^(CHE \d{4}):", text):
            current = m[1]
            fields[current] = {"lines": [n], "pre": "", "co": ""}
            group = None
            continue
        if m := re.fullmatch(r"(Pre|Co)-requisites?: (.*)", text):
            group, text = m[1].lower(), m[2]
        require(group, "unresolved continuation")
        fields[current][group] = (fields[current][group]+" "+text).strip()
        fields[current]["lines"].append(n)
    for label, f in fields.items():
        rules[label] = _rule(f["lines"], f["pre"], f["co"])
    return rules


def diagram_prerequisites(page):
    rules = {}
    for line, limit in zip(PAPER_ROWS, PAPER_ROWS[1:]+(85,), strict=True):
        text = " ".join(page[q] for q in range(line, limit))
        label = CODE.match(text).group()
        prior, co = text[len(label):].strip(), ""
        if line in CO_COLUMN:
            cursor = list(CODE.finditer(prior))[CO_COLUMN[line]].start()
            prior, co = prior[:cursor].strip(), prior[cursor:]
        rules[label] = _rule(list(range(line, limit)), prior, co)
    return rules


def differences(a, b):
    require(set(a) == set(b), "rule domains differ")
    return {k: [tag for tag in ("before", "co") if a[k][tag] != b[k][tag]]
            for k in sorted(a) if any(a[k][tag] != b[k][tag] for tag in ("before", "co"))}


def pathways(p):
    ordinary = {"CHEM "+code: int(value)
                for code, value in re.findall(r"(\d{4}) \((\d+) hours?\)", p[335])}
    replace = {CODE.search(p[n]).group(): int(re.search(r"\((\d+) hours?\)", p[n])[1])
               for n in range(336, 341)}
    require(sum(ordinary.values()) == sum(replace.values())+3 == 17, "chemistry route quantities")
    require("all or nothing" in p[343] and "still required" in p[328], "sequence rule")
    return {
        "lines": [325, 347], "standard": ordinary, "ap_chemistry_labs": ["CHEM 1411", "CHEM 1421"],
        "additional_series": "16XX", "additional_series_unresolved": True,
        "all_or_none": {"required": replace, "select": 1, "units": 3, "labels": CODE.findall(p[342]),
                        "other_requires_approval": ["CHEM 4XXX", "CHEM 5XXX"]},
        "physical": {"recommended": "CHE 4561", "topic": "physical_chemistry_for_engineers",
                     "alternatives": ["CHEM 3410", "CHEM 3610"], "equivalent_possible": True}}


def rules(pages):
    p = pages["chem"]
    official = web_prerequisites(p)
    chart = diagram_prerequisites(pages["chegen"])
    require(len(chart) == len(official) == 22, "prerequisite rows")
    require("prior to Fall 2025" in p[97] and "during or after Fall 2025" in p[107], "cohort break")
    require("warning status" in p[312] and "cannot enroll" in p[313], "progression")
    major = CODE.findall(" ".join(p[i] for i in range(125, 135)))
    accelerated = CODE.findall(p[301])
    core = ["CHE "+n for n in re.findall(r"\d{4}", p[321])]
    progression = ["CHE "+n for n in re.findall(r"\d{4}", p[311])]
    require(len(core) == 12 and len(progression) == 10, "progression sets")
    return {
        "course_rules": {"web_undated": official, "guide_2023": chart},
        "guide_reference": {"source": "chegen", "page": 2, "line_offsets": {"chegen": 0, "chemap": -3,
                                                                                "premed": 0}},
        "differences": differences(official, chart),
        "logic": {"between_groups": "all", "within_group": "any",
                  "permission_scope": "literal_group_only_requires_review",
                  "co_prior_allowed": None},
        "cohort_lists": {"source": "chem", "before_fall_2025": [97, 104], "from_fall_2025": [107, 114],
                         "options": ["general", "data_analytics", "biotechnology", "broad", "pre_med"],
                         "linked_files_verified": False, "old_maps_equivalence": None},
        "chemistry": pathways(p),
        "electives": {"source": "chem", "lines": [121, 149], "accelerated_lines": [298, 304],
                      "che": major, "accelerated_che": accelerated, "topic_approval": ["CHE 4561", "CHE 4562"],
                      "also_meet_engineering_category": True, "engineering_min_courses": 1,
                      "duplicate_credit_verified": False,
                      "technical": {"levels": [2000, 5999],
                                    "subjects": ["APMA", "MATH", "CHEM", "PHYS", "BIOL", "BIOM", "CHE",
                                                 "ENGR", "CE", "CS", "ECE", "MSE", "MAE", "SYS"],
                                    "evsc_numbers": [2050, 2800, 3200, 3600, 3860, 4280, 4640, 4660, 4090],
                                    "excluded": ["PHYS 2010", "PHYS 2020", "ECE 2066", "MSE 2010"],
                                    "exclude_required_che": True,
                                    "approval": ["special_topics", "special_projects", "new_after_2011_12"]},
                      "unrestricted_if_in_sequence": "APMA 1090"},
        "special_topics": {"lines": [222, 223], "courses": ["CHE 4561", "CHE 4562"], "section_review": True},
        "web_progression": {"lines": [309, 321], "scope": "bs", "core": core, "prerequisite_set": progression,
                            "low_pass": ["C-", "D+", "D", "D-", "GC"], "fail": ["F", "NC"],
                            "normal": ["C_or_above", "CR"], "warning_at_low_pass": 1,
                            "probation_min_low_pass": 2, "probation_if_fail_and_low_pass": True,
                            "probation_blocks_new_core": True, "retake_on_failure": True,
                            "transfer_remediation_subject_to_approval": True},
        "guide_progression": {"source": "chegen", "lines": [85, 91], "retake_if_multiple_low_grades": True},
        "guide_notes": {"source": "chegen", "lines": [94, 108], "semester_3_concurrent": ["CHEM 2410", "CHEM 2411"],
                        "physical_crosslisting": ["CHEM 3410", "CHEM 3610"]}}
