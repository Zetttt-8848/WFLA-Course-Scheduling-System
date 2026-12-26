"""Additional Penn undergraduate evidence. No records of individual students."""
from __future__ import annotations

from itertools import combinations
from pathlib import Path
import re

from .parse import ROOT, SCHOOL, LABEL, check_sum
from ...model import read_json
from ...verify import require

PREFIX = SCHOOL + "/p/"
COMM_FILE = Path(__file__).with_name("communication.json")
COMM = ("2d09d25a2631c37768e2", "17dbb6d75aa17f8aa41d", "9d75fd3bbaedf7b6fa51", "6170d52b8e366f8a3703")
CONCENTRATIONS = "https://www.asc.upenn.edu/undergraduate-program/communication-major-requirements/concentrations"
COMM_RULE = {
    "url": CONCENTRATIONS, "locator": "Concentration Requirements",
    "optional": True, "declare_by": "last_add_deadline_final_semester", "major_courses": 14,
    "approved_courses_within_major": 5, "communication": 3, "other": 2,
    "minimum_advanced_communication": 2, "advanced_numbers": [3000, 4999],
    "with_department_permission": {"max": 1, "options": ["COMM 3999", "COMM 4797"]},
}


def communication():
    rows = read_json(COMM_FILE)
    require(len(rows) == len(COMM), "communication concentration count")
    for i, (pid, data) in enumerate(zip(COMM, rows), 145):
        url = f"https://www.asc.upenn.edu/undergraduate/courses?concentration={i}&faculty=All&term=All"
        require(url == data["url"], "concentration")
        require(all(re.fullmatch("[0-9]{4}", k) and len(ts) == len(set(ts)) and
                    all(re.fullmatch(r"(?:Fall|Spring) 20[0-9]{2}", s) for s in ts)
                    for k, ts in data["slots"].items()), "COMM data")
        yield {"program_id": PREFIX + pid, "url": url, "term": "undated_requirements",
               "rule": COMM_RULE, "published_terms": {"COMM " + c: ts for c, ts in data["slots"].items()}}


def communication_options(program_id, *, advertised_term=None):
    """Three distinct standard COMM choices only. Excludes the two other electives and permission routes."""
    data = {d["program_id"]: d for d in communication()}
    require(program_id in data, "unknown concentration")
    info = data[program_id]
    if advertised_term is not None:
        require(advertised_term in {t for d in data.values() for ts in d["published_terms"].values()
                                    for t in ts}, "outside the observed offering terms")
    pool = [c for c, terms in info["published_terms"].items() if advertised_term is None or advertised_term in terms]
    lo, hi = COMM_RULE["advanced_numbers"]
    for option in combinations(sorted(pool), COMM_RULE["communication"]):
        if sum(lo <= int(c[5:]) <= hi for c in option) >= COMM_RULE["minimum_advanced_communication"]:
            yield option


MELC = ROOT + "middle-eastern-languages-cultures-"
ARABIC = {
    "program_id": PREFIX + "2bdc02bb17909d1fd595", "term": "Fall 2026 onward",
    "url": MELC + "arabic-language-literature-ba/middle-eastern-languages-cultures-arabic-language-literature-ba.pdf#page=1",
    "degree_cu": "34", "scope": "partial_language_rule",
    "basic_and_intermediate_span": "ARAB 0100-0400",
    "advanced_count": 3, "examples": ["ARAB 4040", "ARAB 4050", "ARAB 4070", "ARAB 4080", "ARAB 4090"],
}
HISTORICAL = {
    "program_id": None, "term": "2025-26", "as_printed": "2025-08-06", "scope": "no_prior_knowledge",
    "url": MELC + "hebrew-judaica-studies-ba/middle-eastern-languages-cultures-hebrew-judaica-studies-ba.pdf#page=1",
    "degree_cu": "34", "language_cu": "6", "link_status": "withheld_title_and_edition_change",
    "groups": [["HEBR " + c, "JWST " + c] for c in ("0100", "0200", "0300", "0400", "1000")]
              + [["MELC 0303", "JWST 0370"]],
}

JOINT = "https://catalog.upenn.edu/undergraduate/interdisciplinary/"
DUAL = JOINT + "coordinated-dual-degree/"
SUB = JOINT + "coordinated-submatriculation-programs/"
NHCM_ID = PREFIX + "485aa669caeb7e699a0b"
NHCM_URL = "https://www.nursing.upenn.edu/live/files/2387-nhcm-pos-fall-2023-and-laterpdf"
VIPER_ID = PREFIX + "b0549706e8d27d4f1db5"
VIPER = {
    "url": "https://www.viper.upenn.edu/academics/sample-schedules", "term": "historical_undated",
    "evidence": "retrospective_page_counts_only", "templates": 2,
    "templates_with_year_code": 2, "templates_with_first_four": 2, "terms": 16,
}


def interdisciplinary():
    for url, rows in [
        (SUB, [
            ("eacb0f08c367636fc431", "BA+JD", dict(normally_apply_year=3, normally_apply_term=1,
                                                   cu_at_application=["16", "23.99"], law_start_year=4)),
            ("1c9e3f7d18002f58adcd", "BSN+JD", dict(apply_during_bsn=True, tracks=["traditional", "accelerated"])),
            ("5a0059ef557b7a7eb4c7", "BAS/BSE+JD", dict(apply_year=3, law_start_year=4, years=[3, 3])),
            ("3d2026b1e1daf6f400ee", "MLS", dict(start_year=1, years=4, options=["double_science", "masters"])),
            ("39e188cbe554ca844a8c", "Wharton+JD", dict(apply_year=3, law_start_year=4, years=[3, 3])),
        ]),
        (DUAL, [
            ("d3827f65ed653cf521da", "BA+BS(Econ)", dict(years=4, language_options=11)),
            ("3f16986b84e1fdf03c8b", "BAS/BSE+BS(Econ)", dict(concurrent=True)),
            (NHCM_ID[len(PREFIX):], "BSN+BS(Econ)", dict(concurrent=True, years=5)),
            ("4ca6390e14bca79898b4", "BA+BS(Econ)", dict(approx_annual_intake=25)),
            (VIPER_ID[len(PREFIX):], "BA+BSE", dict(concurrent=True)),
        ]),
    ]:
        for pos, (pid, pairing, facts) in enumerate(rows, 1):
            yield {"program_id": PREFIX + pid, "url": url, "section": pos,
                   "term": "2026-27" if url == SUB else "undated", "pairing": pairing, "facts": facts}


NHCM_FUNDAMENTALS = [
    "STAT 1010", "STAT 1020", "ACCT 1010", "ACCT 1020", "BEPP 2500", "FNCE 1000",
    "FNCE 1010", "MGMT 1010", "MKTG 1010", "OIDD 1010",
]
NHCM_RULES = {
    "locator": "page 3, ** through ****",
    "fundamentals_include": NHCM_FUNDAMENTALS,
    "fulfills": {"NURS 3300": ["LGST 1000", "LGST 1010"], "NURS 4000": "Wharton senior capstone"},
    "printed_offering": {"NURS 4000": {"season": "spring", "calendar_year_parity": "odd"}},
    "approval_required": {"NURS 3890": "Technology Innovation and Analytics"},
}


def nhcm():
    """Ten school-authored sample terms. No start year inferred from parity."""
    # Page order, then printed Course Units and each line in that term.
    language = ("if_needed", "", "1", "language")
    fundamental = ("open", "", "1", "business_fundamental")
    breadth = ("open", "", "1", "humanities_social_cross_cultural")
    management = ("open", "", "1", "health_care_management")
    grid = [
        (1, "fall", "5.5", [
            "BEPP 1000", ("unresolved_alternative", "MATH 1400", "1", "math"), ("WH 1010", "0.5"),
            ("NURS 0061", "0.5"), "NURS 0068", ("NURS 1010", "0.5"), language]),
        (1, "spring", "5.5", [
            "NURS 0065", ("NURS 1630", "2"), ("NURS 1020", "0.5"), "STAT 1010", language]),
        (2, "fall", "5.5", [
            "NURS 1030", ("NURS 1640", "2"), "STAT 1020", "BEPP 2500", ("WH 2010", "0.5")]),
        (2, "spring", "4", [("NURS 1650", "2"), "HCMG 1010", fundamental]),
        (3, "fall", "5.5", [
            ("examples_only", "NURS 3300|PHIL 1342|NURS 5250|BIOE 4010|BIOE 6010|BIOE 4020", "1", "health_ethics"),
            ("MGMT 3010", "0.5"), management, fundamental, fundamental, breadth]),
        (3, "spring", "5.5", [("NURS 2150", "1.5"), management, fundamental, fundamental, breadth]),
        (4, "fall", "5", [("joint_cell", "NURS 2450|NURS 2550", "3", "nursing"), fundamental, breadth]),
        (4, "spring", "5", [("joint_cell", "NURS 2250|NURS 2350", "3", "nursing"), "NURS 4000", fundamental]),
        (5, "fall", "4.5", [
            ("NURS 3820", "1.5"), fundamental, management, ("open", "", "1", "business_breadth")]),
        (5, "spring", "5.5", [
            ("NURS 3900", "3"), ("NURS 3890", "0.5"), breadth, ("open", "", "1", "business_breadth_global")]),
    ]
    terms = []
    for y, season, cu, rows in grid:
        items = []
        for i, v in enumerate(rows, 1):
            if isinstance(v, str):
                v = (v, "1")
            mode, label, value, marker = v if len(v) == 4 else ("one", *v, None)
            labels = label.split("|") if label else []
            require(all(LABEL.fullmatch(c) for c in labels), "nursing code")
            items.append({"position": i, "codes": labels, "cu": value, "markers": [marker] if marker else [],
                          "part": None, "kind": mode})
        terms.append({"year": y, "season": season, "items": items, "cu": cu, "page": 1 if y < 3 else 2,
                      "balance": check_sum(items, cu)})
    require(all(t["balance"] == "exact" for t in terms) and check_sum(terms, "51.5") == "exact", "NHCM balance")
    return {"url": NHCM_URL, "program_id": NHCM_ID, "id": NHCM_URL + "#sample",
            "cohort": "Fall 2022 onward on page 1", "filename_scope": "Fall 2023 onward",
            "temporal_review": True, "cu": "51.5", "includes_language": True,
            "rules": NHCM_RULES, "verified_cu": True, "balance": "exact", "terms": terms, "kind": "coded",
            "fragments": [], "ordered_eight": False, "repeated_term_label": False,
            "years_with_codes": sorted({t["year"] for t in terms if any(r["codes"] for r in t["items"])})}
