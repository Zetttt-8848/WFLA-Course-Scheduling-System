"""Field-level checks of public course rules, split by authority and edition."""
from __future__ import annotations

from collections import defaultdict
import json
import re

from ...model import digest, packed
from ...verify import require


ENG = "https://engineering.virginia.edu/"
SIS = ("https://sisuva.admin.virginia.edu/psc/ihprd/UVSS/SA/s/WEBLIB_HCX_CM.H_CLASS_DETAILS."
       "FieldFormula.IScript_Main?class_nbr={}&institution=UVA01&term=1268")
CATALOG = ("CHE", "APMA", "CrossDisciplinary", "Physics", "Chemistry", "EngCompSci", "STS")
URLS = {
    **{name: "https://hooslist.virginia.edu/CourseCatalog/Group/"+name for name in CATALOG},
    "core": ENG+"undergraduate-study/current-undergrads/new-students/summer-advising-and-enrollment",
    "orientation": ENG+"sites/default/files/_common/offices/UndergradPrograms/"
                      "Summer%202026%20New%20Student%20Orientation%20(Updated%20Compressed).pdf",
    "senior": ENG+"department/engineering-and-society/academics/e-s-curriculum",
    "transfer": ENG+"undergraduate-study/future-undergrads/transferring-uva-engineering",
    "lab": "https://chemistry.as.virginia.edu/first-and-second-years",
    "withdraw": "https://chemistry.as.virginia.edu/policies",
    **{"sis"+i: SIS.format(i) for i in ("13519", "19887")},
}

# source, course, indexed condition line, required before, required together, other conditions.
# Semicolon separates required groups. Slash separates alternatives inside a group.
# Conditions outside ordinary timing use their own tokens. No grade or permission is assumed here.
CATALOG_FIELDS = (
    ("CHE", "CHE 2202", 26, "", "APMA 2120", ""),
    ("CHE", "CHE 2215", 32, "CHEM 1410/CHEM 1610/CHEM 1810;APMA 1110/MATH 1320", "", "discussion"),
    ("CHE", "CHE 2216", 38, "CHE 2215;CS 1110/CS 1111/CS 1112/CS 1113",
     "APMA 2130/MATH 3250/APMA 2501@differential_equations_linear_algebra", "laboratory"),
    ("CHE", "CHE 2246", 44, "CHEM 1410/CHEM 1810", "", ""),
    ("CHE", "CHE 3316", 58, "CHE 2202;CHE 2215", "", ""),
    ("CHE", "CHE 3318", 64, "CHE 2216;CHE 3316", "CHE 3322", ""),
    ("CHE", "CHE 3321", 70, "APMA 2130;CHE 2215;CHE 2216", "", ""),
    ("CHE", "CHE 3322", 76, "CHE 2216;CHE 3316;CHE 3321", "", ""),
    ("CHE", "CHE 3347", 82, "CHE 2216;CHE 2246;CHE 3321", "CHE 3318;CHE 3322", ""),
    ("CHE", "CHE 3398", 88, "CHE 2215;CHE 3316;CHE 3321", "CHE 3322", "discussion_and_lab"),
    ("CHE", "CHE 3610", 94, "APMA 2130;CHEM 1420/equivalent", "", "equivalence_scope_review"),
    ("CHE", "CHE 4417", 101, "CHEM 1620;APMA 2130;intro_cell_molecular/permission", "", "permission_scope_review"),
    ("CHE", "CHE 4438", 107, "CHE 3318;CHE 3322", "CHE 4475", ""),
    ("CHE", "CHE 4442", 113, "permission", "", ""),
    ("CHE", "CHE 4445", 119, "CHE 3321/MAE 3210", "CHE 3322/MAE 3140", ""),
    ("CHE", "CHE 4448", 125, "CHE 3322", "", ""),
    ("CHE", "CHE 4449", 131, "", "CHE 3321/BME 3240/MAE 3140", "prior_or_same"),
    ("CHE", "CHE 4450", 137, "CHEM 1410/CHEM 1610/CHEM 1810;CHE 2202/MAE 2100/MSE 3050", "", ""),
    ("CHE", "CHE 4452", 144,
     "CS 1110/CS 1111/CS 1112/CS 1113/cs1110_placement/APMA 2130/MATH 3250/APMA 3110/CHE 2216/equivalent", "", ""),
    ("CHE", "CHE 4456", 150, "", "", "year4_in_che_or_bme"),
    ("CHE", "CHE 4474", 156, "CHE 3318;CHE 3322", "CHE 4475", ""),
    ("CHE", "CHE 4475", 163, "CHE 3318;CHE 3322", "CHE 4474", ""),
    ("CHE", "CHE 4476", 169, "CHE 2216;CHE 3318;CHE 3322;CHE 4474;CHE 4475", "", "discussion_and_lab"),
    ("CHE", "CHE 4491", 175, "CHE 3318;CHE 3322;CHE 3398", "", "discussion_and_lab"),
    ("CHE", "CHE 4561", 182, "permission", "", "year3_or_4"),
    ("CHE", "CHE 4562", 189, "permission", "", "year4"),
    ("APMA", "APMA 1110", 31, "APMA 1090/MATH 1310", "", ""),
    ("APMA", "APMA 2120", 44, "APMA 1110/MATH 1320", "", ""),
    ("APMA", "APMA 2130", 50, "APMA 1110/equivalent", "", "engineering_ug"),
    ("APMA", "APMA 3110", 75, "APMA 2120/equivalent", "", "no_credit_with_APMA_3120"),
    ("Physics", "PHYS 1425", 69, "", "MATH 1320/equivalent", ""),
    ("Physics", "PHYS 1429", 75, "", "PHYS 1425/PHYS 1420", ""),
    ("CrossDisciplinary", "ENGR 1010", 18, "", "", "first_year_engineering_or_consent"),
    ("CrossDisciplinary", "ENGR 1020", 24, "", "", "first_year_engineering_or_consent"),
    ("CrossDisciplinary", "ENGR 1410", 31, "", "", "first_year_rodman"),
    ("CrossDisciplinary", "ENGR 1420", 37, "", "", "first_year_rodman"),
    ("Chemistry", "CHEM 1410", 32, "", "", "withdrawal_impacts_lab"),
    ("Chemistry", "CHEM 1411", 38, "", "CHEM 1410/CHEM 1610/CHEM 1810", "prior_or_same;withdrawal_link"),
    ("EngCompSci", "CS 1110", 24, "", "", "intro_credit_ceiling;no_after_2100_or_3140"),
    ("EngCompSci", "CS 1111", 30, "", "", "intro_credit_ceiling;no_after_2100_or_3140;experience_expected"),
    ("EngCompSci", "CS 1112", 36, "", "", "intro_credit_ceiling;no_after_2100_or_3140;no_prior_programming"),
    ("EngCompSci", "CS 1113", 41, "", "", "intro_credit_ceiling;no_after_2100_or_3140"),
    ("STS", "STS 2600", 198, "", "", "engineering_year2_3_4"),
    ("STS", "STS 4500", 314, "", "", "in_residence;not_together_4600"),
    ("STS", "STS 4600", 328, "STS 4500", "", "in_residence;not_together_4500"),
)


def groups(s):
    return [g.split("/") for g in s.split(";")] if s else []


def read_catalog(index):
    catalog = {}
    for key, code, line, before, together, flags in CATALOG_FIELDS:
        page = index[key]
        first = max(n for n, v in page.items() if n < line and re.fullmatch(r"[A-Z]+ \d{4}", v))
        require(page[first] == code and code not in catalog, f"catalog heading {code}")
        condition = page[line]
        numbers = re.findall(r"\d{4}", before+" "+together)
        require(all(n in condition for n in numbers), f"course reference {code}")
        require(not before or re.search("pre.?req", condition, re.I), f"prerequisite wording {code}")
        require(not together or re.search("co.?req|concurrent", condition, re.I), f"corequisite wording {code}")
        require("permission" not in before or "permission" in condition.lower(), f"permission {code}")
        if key == "EngCompSci":
            require(all(i in condition for i in ("1110", "1111", "1112", "1113", "1120", "2100", "3140")),
                    "intro credit exclusion")
        catalog[code] = {"key": key, "heading": first, "line": line, "before": groups(before),
                         "co": groups(together), "conditions": flags.split(";") if flags else []}
    return catalog


def read_rules(index):
    def check(key, line, *fragments):
        value = index[key][line].casefold()
        require(all(s.casefold() in value for s in fragments), f"review {key} L{line}")

    check("core", 48, "end of spring")
    check("core", 51, "1410/1411")
    check("core", 54, "1110, 1111, 1112, or 1113")
    check("core", 55, "1425/1429")
    check("transfer", 127, "APMA 1110", "MATH 1320")
    check("orientation", 56, "Rodman", "1410")
    check("orientation", 55, "HSS Elective 3")
    check("orientation", 57, "without prior", "1411")
    check("orientation", 58, "must remain")
    check("orientation", 60, "not enrolled")
    check("orientation", 61, "spring 2027")
    check("orientation", 94, "1110", "50-minute")
    check("orientation", 96, "mandatory", "75 min")
    check("orientation", 100, "1112", "75-minute")
    check("orientation", 102, "built-in lab")
    check("orientation", 124, "1420")
    check("lab", 230, "Advanced Placement", "previous semester")
    check("withdraw", 191, "withdraw", "drop", "1411", "1421")
    check("withdraw", 195, "C-", "1420")
    check("senior", 57, "4500", "4600", "fourth year")
    check("senior", 61, "two-semester")
    check("STS", 314, "residence", "simultaneously")
    check("STS", 328, "residence", "simultaneously", "Prerequisites: STS 4500")
    check("EngCompSci", 36, "no previous programming")
    check("Chemistry", 38, "concurrently or prior")
    check("CHE", 163, "co-requisite: CHE 4474")
    check("CHE", 156, "corequisite CHE 4475")
    for num in ("19887", "13519"):
        page = index["sis"+num].values()
        require(num in page and "Lecture Required, Workshop Required" in page, "SIS component identity")
    fall = []
    for n in (45, 47, 49, 51, 52, 53):
        m = re.search(r"((?:APMA|CHEM|ENGR) \d{4})\*{0,2} \(?(\d)\)?$", index["orientation"][n])
        require(m, "sample course credits")
        fall.append({"course": m[1], "units": int(m[2]), "line": n})
    return {
        "catalog": read_catalog(index),
        "first_year": {
            "by_spring": ["calculus_I", "calculus_II", "CHEM 1410", "CHEM 1411", "ENGR 1010", "ENGR 1020",
                          "intro_programming", "PHYS 1425", "PHYS 1429", "math_science_elective", "HSS"],
            "intro_programming": ["CS 1110", "CS 1111", "CS 1112", "CS 1113"],
            "intro_max_one_credit_course_including": ["CS 1120"],
            "core_lines": [46, 57],
            "orientation_pages": [11, 12, 16, 20], "standard_fall_math_choose_one": fall[:3],
            "standard_fall_other": fall[3:], "HSS_fall_units": 3,
            "rodman": {"ENGR 1010": "ENGR 1410", "ENGR 1020": "ENGR 1420"},
            "CHEM 1411": {"when": "without_prior_transfer_or_dual_credit", "enrolled_fall": "retain_fall",
                          "not_enrolled_fall": "register_november_for_spring_2027", "lines": [57, 61]},
            "CHEM 1410": {"verified_component_witnesses": ["19887", "13519"], "term": "2026_fall",
                          "required": ["Lecture", "Workshop"], "specific_section_pairing": None},
            "CS 1110": {"lecture_minutes": [50, 50, 50], "mandatory_lab_minutes": [75]},
            "CS 1112": {"lecture_minutes": [75, 75, 75], "integrated_lab": True},
        },
        "senior": {"scope": "all_engineering", "required": ["STS 2600", "STS 4500", "STS 4600"],
                   "year4_two_terms": ["STS 4500", "STS 4600"], "lines": [51, 57, 61]},
        "chemistry": {"credit_or_together": {"CHEM 1411": ["CHEM 1410", "qualifying_ap"]}, "lab_lines": [228, 235],
                      "withdrawal_without_credit": {"CHEM 1410": "CHEM 1411"}, "withdraw_lines": [191, 195],
                      "before": {"CHEM 1420": {"CHEM 1410": "C-"}, "CHEM 1421": {"CHEM 1411": "credit"}}},
        "transfer_math": {"calc2": ["APMA 1110", "MATH 1320"], "line": 127, "scope": "engineering_transfer"},
    }


def extract(raw):
    index, docs = {}, {}
    for line in raw.read_text(encoding="utf-8").splitlines():
        key, page = json.loads(line)
        require(key in URLS and key not in index and page["url"] == URLS[key], "source key drift")
        rows = page["rows"]
        index[key] = {n: text for n, _, text in rows}
        require(len(index[key]) == len(rows), "ambiguous locator")
        docs[key] = {"url": page["url"], "raw_sha256": None, "projection_sha256": digest(packed(page).encode()),
                     "indexed_lines": sorted(index[key]), "access": "public_search_excerpt" if key.startswith("sis")
                     else "public_indexed", "edition": "summer_2026" if key == "orientation" else
                     "fall_2026" if key.startswith("sis") else "undated"}
    require(index.keys() == URLS.keys(), "incomplete evidence set")
    return docs, read_rules(index)
