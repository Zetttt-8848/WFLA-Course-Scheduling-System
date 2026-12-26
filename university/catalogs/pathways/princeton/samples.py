"""School-authored examples. No student sequences. Annual columns stay annual when seasons are unclear."""
from __future__ import annotations

from itertools import product
import re

from ...verify import require
from .announcement import AB, BSE, SCHOOL, ACCESSED, catalog

# Public index presentations. Lines count from the numbered webpage text, PDF pages from file start.
CBE = "Chemical and Biological Engineering"
ECE = "Electrical and Computer Engineering"
MAE = "Mechanical and Aerospace Engineering"
SOURCES = {
    "cbe": {"title": CBE, "degree": BSE, "edition": None,
            "url": "https://cbe.princeton.edu/undergraduate/path-graduation",
            "locator": "Sample Curriculum, lines 124–147"},
    "phy": {"title": "Physics", "degree": AB, "edition": None,
            "url": "https://phy.princeton.edu/typical-courses", "locator": "Typical Courses, lines 90–121"},
    "ece": {"title": ECE, "degree": BSE, "edition": "2026-2027",
            "url": "https://ece.princeton.edu/sites/g/files/toruqf1836/files/documents/"
                   "12-7-26_ay26-27_ece_ug_detailed_hbook.pdf",
            "locator": "4.1, PDF pp.10–11, lines 469–550"},
    "mae": {"title": MAE, "degree": BSE, "edition": "class of 2029 and later",
            "url": "https://mae.princeton.edu/sites/g/files/toruqf7696/files/documents/"
                   "MAE-UG%20HANDBOOK%20Class%202029.pdf",
            "locator": "III.B, PDF p.16, lines 459–518. Track tables PDF pp.19,23,26"},
}
CATEGORIES = {
    "hs": "humanities_social_science", "comp": "computing", "wr": "writing",
    "pe": "program_elective", "op": "open_elective", "el": "elective", "eng": "engineering_science",
    "dep": "departmental_elective", "te": "technical_elective", "um": "upper_math",
    "m": "math", "nt": "nontechnical_elective", "jp": "junior_paper", "th": "senior_thesis",
    "mm": "math_or_mae_3xx",
}

# A space-separated token represents a single combined cell. "|" or "?" never adds a second slot.
# "?" retains a slash ambiguity and is not offered as a verified choice.
def _items(spec):
    for position, token in enumerate(spec.split(), 1):
        explicit, options = [], []
        suffix = None
        head, sep, rest = token.partition("?")
        if sep:
            suffix = rest
        for symbol in head.split("|"):
            if symbol in CATEGORIES:
                options.append(CATEGORIES[symbol])
                continue
            match = re.fullmatch(r"([A-Z]{3})(\d{3}[A-Z]?)", symbol)
            require(match, "invalid coded cell")
            explicit.append(f"{match[1]} {match[2]}")
        kind = ("unresolved_slash" if sep else "one_of" if "|" in head
                else "category" if options else "code")
        yield {"position": position, "kind": kind, "codes": explicit, "categories": options,
               "unresolved_suffix": suffix, "units": None}


def _path(key, variant, terms, note, *, couplings=None):
    source = SOURCES[key]
    program = catalog()[source["degree"], source["title"]]
    return {"id": f"princeton-{key}-{variant}", "name": source["title"], "school_id": SCHOOL,
            "program_id": program["program_id"], "unit_ids": program["unit_ids"], "degree": program["degree"],
            "variant": str(variant), "edition": source["edition"], "url": source["url"], "accessed": ACCESSED,
            "locator": source["locator"], "status": "reference_only", "scope": "department_example",
            "note": note, "source_bytes_sha256": None, "couplings": couplings or [],
            "terms": [{"year": y, "season": season, "source_lines": [first, last], "items": list(_items(spec))}
                      for y, season, first, last, spec in terms]}


def load_paths():
    paths = [
        _path("cbe", "baseline", [
            (1, "Fall", 129, 132, "MAT103 PHY103 CHM201 hs"),
            (1, "Spring", 129, 133, "MAT104 PHY104 CHM202 comp wr"),
            (2, "Fall", 134, 138, "MAT201 CBE245 CHM301 pe hs"),
            (2, "Spring", 134, 138, "CBE246 MOL214 MAE305 MAT202 hs"),
            (3, "Fall", 139, 143, "CBE250 CBE341 pe pe hs"),
            (3, "Spring", 139, 142, "CBE346 CBE441 pe hs"),
            (4, "Fall", 144, 147, "CBE442 CBE498 pe hs"),
            (4, "Spring", 144, 147, "CBE499 hs op op"),
        ], "未计入 AP 的基准示例，未标届别。"),
        _path("phy", "typical", [
            (1, "Fall", 95, 95, "PHY103?5"),
            (1, "Spring", 95, 96, "PHY104?6 MAT204?1"),
            (2, "Fall", 102, 103, "PHY205?7 MAT203?2"),
            (2, "Spring", 102, 103, "PHY208 mm"),
            (3, "Fall", 109, 113, "PHY305 PHY301 mm jp"),
            (3, "Spring", 109, 113, "PHY304 PHY312 jp"),
            (4, "Fall", 117, 117, "el"), (4, None, 120, 120, "th"),
        ], "物理典型课程片段。原表以单个数字缩写备选后缀，保留待核。论文跨列，未分学期。"),
        _path("ece", "no-ap", [
            (1, None, 470, 479, "MAT103 PHY103 CHM207 wr MAT104 PHY104 COS126 hs hs"),
            (2, None, 480, 491, "MAT203 ECE206|ECE308 eng hs MAT204 ECE201 ECE203 el hs"),
            (3, None, 492, 500, "dep dep um el hs ECE302 dep te hs"),
            (4, None, 501, 509, "dep ECE498 hs el dep ECE499 el el"),
        ], "示例 1，数学、物理、化学均无 AP。仅按年标注，Math 与 Chem 正规化为 MAT 与 CHM。"),
        _path("ece", "math-one", [
            (1, None, 511, 520, "MAT104 PHY103?EGR151 CHM207 wr MAT203 PHY104?EGR153 COS126 hs hs"),
            (2, None, 521, 532, "MAT204 ECE206|ECE308 eng hs ECE201 ECE203 um el hs"),
            (3, None, 533, 541, "dep dep te el hs ECE302 dep te hs"),
            (4, None, 542, 550, "dep ECE498 hs el dep ECE499 el el"),
        ], "示例 2，数学免一门。仅按年标注，未自动判定 PHY 与 EGR 的斜线关系。"),
    ]
    for i, (line, spring_line, stop, spring) in enumerate((
        (466, 473, 479, "m MAE206 MAE222 MAE224 nt"), (480, 487, 492, "m MAE321 MAE222 MAE224 nt"),
        (493, 500, 506, "nt MAE206 MAE321 MAE222 MAE224"),
    ), 1):
        paths.append(_path("mae", f"standard-{i}", [
            (2, "Fall", line + 1, spring_line - 1, "m MAE223 MAE221 nt|MAE305 nt"),
            (2, "Spring", spring_line, stop, spring),
        ], "二年级通用示例，工程物理方向可替代。选修与 MAE 305 是同一个槽。"))
    for track, begin, junior, senior, s1, s2, y3, s3, s4 in (
        ("mechanical", 579, 585, 591, "MAE221 MAE223 MAE305 HIS225 PHI202",
         "MAE321 MAE206 MAE222 MAE224 THR385", "AAS201 COS217 MAE322 MAE323 MAE324 ENE422 MAE433 GER211 SPI365",
         "MAE423 MAE421 MAE345", "ECE304 MUS350 MAE426"),
        ("aerospace", 719, 725, 731, "AST250 MAE221 MAE223 MAE305 VIS263",
         "MAE206 MAE222 MAE224 MAE321 THR385", "COM351 ART214 MAE322 ENG275 MAE324 MAE426 PSY254 MAE323 REL280 NEU202",
         "MAE335 MAE341 MAE433", "MAE342 PSY255 CLA226"),
        ("joint", 830, 836, 842, "ENV377 MAE221 MAE223 MAT202 PHI202",
         "CLA219 MAE206 MAE222 MAE224 MAE321", "ART233 MAE323 MAE305 MAE427 MAE324 NEU325 MAE335 PSY309 REL280",
         "MAE322 MAE341 MAE433", "CBE260 CLA226 MAE342"),
    ):
        paths.append(_path("mae", track, [
            (2, "Fall", begin, begin + 4, s1), (2, "Spring", begin, begin + 4, s2),
            (3, None, junior, junior + 4, y3),
            (4, "Fall", senior, senior + 3, s3 + " MAE498|MAE498G"),
            (4, "Spring", senior, senior + 3, s4 + " MAE499|MAE499G"),
        ], "系方方向样表。三年级第二列表头缺季节，全年保留。论文须配对，项目与个人方向不可混搭。",
            couplings=[{"year": 4, "allowed_pairs": [["MAE 498", "MAE 499"], ["MAE 498G", "MAE 499G"]],
                        "lines": [550, 554]}]))
    return paths


def term_options(path, year, season):
    """Verified coded alternatives and still-open categories. Excludes ambiguous and undated cells."""
    require(season in ("Fall", "Spring"), "only explicitly dated terms can be expanded")
    for t in path["terms"]:
        if t["year"] != year or t["season"] != season:
            continue
        if any(s["kind"] == "unresolved_slash" for s in t["items"]):
            raise ValueError("unresolved shorthand")
        for selection in product(*(s["codes"] + s["categories"] for s in t["items"])):
            yield selection


def paired_options(path, year):
    """Exact combinations within a printed two-term example, retaining senior-thesis coupling."""
    for fall, spring in product(term_options(path, year, "Fall"), term_options(path, year, "Spring")):
        if all(any(f in fall and s in spring for f, s in rule["allowed_pairs"])
               for rule in path["couplings"] if rule["year"] == year):
            yield fall, spring


MAE_RULES = {
    "url": SOURCES["mae"]["url"], "lines": [507, 518], "prior": {"MAE 322": ["MAE 321"]},
    "mae_305_advised_year": 2, "mae_305_may_defer_to": 3, "programming_deadline_year": 2,
    "year_2": {"Fall": {"slots": 5, "approx_workload_course_equivalents": 5.5},
               "Spring": {"slots": 5, "approx_workload_course_equivalents": 4.5}},
    "load_reason": "MAE 221 含实验，MAE 224 独列，成绩涉及两个学期的实验。工作量非学分。",
}
