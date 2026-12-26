"""Tufts directory identities and departmental variants. The label index is for discovery only."""

import re
from ...model import clean
from ...verify import require
from .locators import LINKS, URLS

SCHOOL = "tufts.edu"
SUBJECTS = """
AFR AMER ANTH ARB ARCH ASL AST BIO BME CEE CH CHBE CHEM CHNS CIS CLS COMP CS CSHD CVS DH
DNC DR DS EC ECS ED EE ELS EM EN ENG ENP ENGR ENV ENVS EOS ES EXP FAH FMS FR GER GIS
GRK HAA HEB HIST HST ILCS ILVS INTR ITAL JPN JS LAS LAT LING MATH ME MUS NU NUTR OTS
PHIL PHYS PJS PS PSY RCD REL RL RS RUS SOC SPN STS TC TPS UEP VISC VMS WGSS
""".split()
ALIASES = {s: s for s in SUBJECTS}
ALIASES.update({"ANTHROPOLOGY": "ANTH", "ARABIC": "ARB", "BIOLOGY": "BIO", "CHEMISTRY": "CHEM",
                "COMPUTER SCIENCE": "CS", "ECONOMICS": "EC", "EDUCATION": "ED",
                "ELECTRICAL ENGINEERING": "EE", "ENGINEERING SCIENCE": "ES",
                "ENGINEERING MANAGEMENT": "EM", "ENGLISH": "ENG", "GERMAN": "GER", "HISTORY": "HIST",
                "ITALIAN": "ITAL", "LINGUISTICS": "LING", "MATHEMATICS": "MATH",
                "PHY": "PHYS", "PHYSICS": "PHYS", "PHILOSOPHY": "PHIL",
                "PSYCHOLOGY": "PSY", "RUSSIAN": "RUS", "SPANISH": "SPN"})
CODE = re.compile(r"\b(" + "|".join(sorted(ALIASES, key=len, reverse=True)) +
                  r")[- ]?(\d{1,4}[A-Z]?)\b(?![- ]level)", flags=re.I)
TOTALS = {
    10: [15, 19, 22, 34, 88, 94, 95, 98, 110, 132, 144, 173, 191, 201, 213, 219, 222, 238, 239, 240,
         242, 243, 244, 245, 247, 248, 305, 309, 310, 322, 327, 338, 340, 344, 347, 349, 350, 351, 359, 367, 377, 402],
    11: [2, 14, 66, 87, 291, 333], 12: [11, 101, 138, 246, 286], 13: [129, 155],
    14: [128], 15: [196], 16: [47], 17: [10, 53, 55], 38: [119],
}
SHU = {30: [19, 22, 88, 94, 95, 98, 144, 327, 338, 340, 344, 367, 377], 34: [380]}
DEGREE_SHU = {120: [40, 111, 156, 273, 369]}
REVIEW = {111: "14_vs_15_CS", 331: "15_vs_11", 335: "12_vs_11", 369: "BFA_family_match_only",
          188: "shared_engineering_degrees_page", 219: "Art_History_department_alias",
          3410: "external_examples_not_imported", 16: "engineering_second_major_link_only"}
COHORT = {10: "Fall_2025_effective", 82: "entry_Fall_2025_onward_renamed", 87: "entry_Fall_2026_transition",
          260: "entry_2023_and_2025_transitions", 261: "entry_2023_and_2025_transitions",
          138: "class_2027_statistics_transition", 456: "Fall_2024_ILCS_change", 369: "2026-27"}


def text(node):
    return clean(" ".join(node.itertext()))


def body(raw):
    from lxml import html
    page = html.fromstring(raw.decode("utf-8"))
    b = (page.xpath("//main") or page.xpath("//body"))[0]
    for n in b.xpath(".//aside|.//script|.//nav|.//footer|.//form|.//style|.//svg"):
        n.drop_tree()
    return b


def labels(s):
    return sorted({f"{ALIASES[a.upper()]} {b.upper()}" for a, b in CODE.findall(s)
                   if a.isupper() or len(a) > 2 or a in ("EE", "EC", "EN", "ES", "PS", "CH")})


def restricted(s, ref, name):
    """Select the right section of shared pages before indexing."""
    spans = {
        16: ("Minors The Department", "In addition to providing"),
        19: ("Second Major in Biomedical Engineering (BED)", "Second Major in Biomedical Sciences (BES)"),
        20: ("Bachelor of Science in Biomedical Engineering (BSBME)", "Second Major in Biomedical Engineering (BED)"),
        22: ("Second Major in Biomedical Sciences (BES)", None),
        40: ("Chemical Engineering - BSCHE", "Minors The Department"),
        47: ("ACS-Certified Chemistry Major The American", "Degree Sheet Submission"),
        55: ("Chemistry Major The Bachelor", "ACS-Certified Chemistry Major The American"),
        363: ("Major in Spanish Cultural Studies", "Major in Spanish Literature Option"),
        364: ("Major in Spanish Literature Option", None),
    }
    if ref == 349:
        mid = "Major in French & Francophone Cultural Studies"
        spans[349] = (mid, None) if "Cultural" in name else (
            "Major in French & Francophone Literary Studies", mid)
    if ref == 188:
        mid = "Bachelor of Science in Engineering Science (BSES)"
        spans[188] = (mid, "Bachelor of Science (No Major)") if name == "Engineering Science" else (
            "Bachelor of Science in Engineering Physics (BSEP)", mid)
    for x in ("Student Resources", "Office Hours", "Degree Sheet Submission Instructions", "Department Chair"):
        if x in s and ref not in (47, 55):
            s = s.split(x, 1)[0]
    if ref not in spans:
        return s
    first, last = spans[ref]
    start = s.index(first)
    return s[start:s.index(last, start) if last else None]


def listed(v):
    # English gives a lower boundary and range. Romance lists two labels for one shared course.
    return v["ref"] not in (191, 359) and len(v["labels"]) >= 2


def amounts(groups, ref):
    return next((n for n, refs in groups.items() if ref in refs), None)


def page(p, get):
    out = {k: p[k] for k in ("school_id", "program_id", "name", "unit_ids")}
    variants = []
    for ref in LINKS[p["name"]]:
        local = restricted(text(get(ref)), ref, p["name"])
        require(len(local) > 30, f"short section {ref}")
        tokens = labels(local) if ref not in (16, 3410, 369, 456) else []
        if ref == 40:
            require("ChBE10 and 11" in local, "chemical engineering pair")
            tokens = sorted(set(tokens) | {"CHBE 11"})
        variants.append({"ref": ref, "url": URLS[ref], "labels": tokens, "edition": COHORT.get(ref),
                         "review": REVIEW.get(ref), "course_count": amounts(TOTALS, ref),
                         "major_shu": amounts(SHU, ref), "degree_shu": amounts(DEGREE_SHU, ref)})
    return {**out, "variants": variants}
