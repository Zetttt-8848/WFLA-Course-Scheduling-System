"""Institutional templates. Shared examples are never duplicated into independent demand counts."""
from __future__ import annotations

from ...model import read_rows
from ...verify import require
from ..chicago import records as cmsc
from .menu import RELEASE, ACCESSED, SCHOOL, catalog
from .project import panels

FIRST = "First-quarter guidance"
GENERAL = "Physical and biological core"
SALC = "South Asian Languages and Civilizations"
RIGHTS = "Human Rights"

# Window and associated potential fields. These are OR routes to the same sample.
AUTUMN = [
    (78, 80, ["Economics", "Public Policy"], None),
    (83, 86, ["Psychology"], None),
    (90, 92, ["English Language and Literature", "Art History"], None),
    (95, 98, ["Political Science", "History"], None),
    (103, 105, ["Physics"], None), (109, 111, ["Mathematics", "Physics"], None),
    (115, 118, ["Chemistry"], None),
    (121, 123, ["Computer Science"], None), (127, 129, ["Computer Science"], None),
    (134, 136, [], "pre_health"), (140, 143, [], "pre_health"), (147, 150, [], "pre_health"),
    (155, 158, [], "exploring_humanities_social_sciences"), (162, 165, [], "exploring_humanities_social_sciences"),
    (168, 170, [], "exploring_stem"), (174, 176, [], "exploring_stem"),
]

# Sequence elements retain the actual units per row, not a division of the row total.
SALC_EXAMPLES = {
    "languages": [(35, 200, "SALC", [20100, 20200]), (36, 300, "TBTN", [20100, 20200, 20300]),
                  (37, 100, "ANTH", [25500]), (38, 100, "SALC", [20800]), (39, 100, "SALC", [28700]),
                  (40, 300, "URDU", [10100, 10200, 10300])],
    "civilization": [(44, 200, "SALC", [20100, 20200]), (45, 300, "BANG", [30100, 30200, 30300]),
                     (46, 100, "ANTH", [21401]), (47, 100, "SALC", [20400]),
                     (48, 200, "SALC", [20901, 20902]), (51, 100, "SALC", [25302]),
                     (52, 100, "SALC", [23104])],
}
HUMAN_RIGHTS = [
    (2, None, [(123, "law_practice"), (124, "humanities_foundation"),
               (125, "social_science_foundation"), (126, "elective")]),
    (3, None, [(130, "fieldwork_course"), *[(131, "elective")] * 3]),
    (3, "Summer", [(132, "fieldwork_experience")]),
    (4, None, [*[(136, "elective")] * 2, (137, "essay_or_capstone_workshop")]),
]


def load_paths(folder=RELEASE):
    tables = {row["name"]: row for row in panels(folder)}
    refs = catalog()

    def path(src, key, majors, guidance, terms):
        ids = [refs[name]["program_id"] for name in majors]
        return {"id": "hydepark-" + key, "school_id": SCHOOL, "accessed": ACCESSED, "edition": None,
                "source": src, "url": tables[src]["url"], "scope": "institutional_example",
                "program_ids": ids, "potential_majors": majors, "guidance_only": guidance,
                "source_bytes_sha256": None, "status": "reference_only", "terms": terms}

    result = []
    index = {r[0]: r[1] for r in tables[FIRST]["fields"]}
    for start, stop, majors, guidance in AUTUMN:
        require(all(len(index.get(n, [])) == 1 for n in range(start, stop + 1)), "first-quarter example layout")
        items = [{"line": n, "kind": "code", "codes": index[n], "units": None} for n in range(start, stop + 1)]
        result.append(path(FIRST, f"autumn-{start}", majors, guidance,
                           [{"year": 1, "season": "Autumn", "items": items}]))
    for track, rows in SALC_EXAMPLES.items():
        items = [{"line": n, "units": u, "kind": "sequence" if len(codes) > 1 else "code",
                  "codes": [f"{dep} {code}" for code in codes]} for n, u, dep, codes in rows]
        result.append(path(SALC, track, [SALC], None, [{"year": None, "season": None, "items": items}]))
    blocks = [{"year": y, "season": s,
               "items": [{"line": n, "units": None, "kind": "category", "codes": [], "category": kind}
                         for n, kind in entries]} for y, s, entries in HUMAN_RIGHTS]
    result.append(path(RIGHTS, "rights", [RIGHTS], None, blocks))
    return result


def term_options(year, season, *, program_id=None, guidance=None, folder=RELEASE):
    """Only explicitly term-placed examples. Exactly one of program ID and general guidance."""
    require(bool(program_id) != bool(guidance), "provide exactly one filter")
    require(year and season, "no unknown season or year assignment")
    for path in load_paths(folder):
        if program_id and program_id not in path["program_ids"]:
            continue
        if guidance and guidance != path["guidance_only"]:
            continue
        for t in path["terms"]:
            if (year, season) == (t["year"], t["season"]):
                yield {k: path[k] for k in ("id", "url", "program_ids", "guidance_only")} | t


def supply(folder=RELEASE):
    """Compare the autumn menu to just one department. A term-context join, never a date assignment."""
    paths = [p for p in load_paths(folder) if p["source"] == FIRST]
    by_code = {}
    for p in paths:
        for it in p["terms"][0]["items"]:
            by_code.setdefault(it["codes"][0], []).append(p["id"])
    term = "Autumn 2026"
    for row in read_rows(cmsc.RELEASE / "sections.jsonl"):
        if row["term"] == term and row["code"] in by_code and row["waitlist_level"] == "undergraduate":
            yield {**row, "term_status": cmsc.TERMS[term], "example_ids": by_code[row["code"]],
                   "basis": "same_course_label_only", "permission": None, "available_seats": None}
