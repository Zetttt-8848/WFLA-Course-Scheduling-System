"""Reproduce structured Stanford degree facts using the directory's existing public source cache."""
from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

from ...model import BASE, digest, packed, read_json, write_json
from ...plans.collect import candidates
from ...verify import require
from ..records import read_pages, seal, write_shards
from .parse import COURSE, PROGRAM, parse

SCHOOL = "stanford.edu"
RELEASE = BASE / "pathways/stanford/data"
CACHE = Path("tmp/catalogs/cache")


def sources():
    index = {s["source_id"]: s for s in read_json(BASE / "sources.json") if s["school_id"] == SCHOOL}
    for p in candidates(SCHOOL):
        s = index[p["source_id"]]
        require(s["url"] == p["url"] and s["parser"] == "stanford", "unexpected directory source")
        yield {"program_id": p["program_id"], **{k: s[k] for k in
               ("url", "sha256", "accessed", "source_id", "term", "method")}}


def summarize(pages, files):
    nodes = [s for p in pages for s in p["sections"]]
    subplans = [s for s in nodes if s["area"] == "Subplans" and not s["parent"]]
    lists = [g for s in nodes for g in s.get("lists", [])]
    members = [(r, a) for g in lists if g["selector"]["type"] == "course" for r, a in g["children"]]
    codes = [(c, units) for _, items in members for c, units in items if c]
    return {
        "schema": "stanford-bulletin-1", "school_id": SCHOOL, "entry_cohort": None, "term": None,
        "status": "public_program_requirements", "method": "public_html",
        "field": "article / div[role=region] / scrollbar-lagunita / h5 or h6 linked course and program labels",
        "scope": "existing primary Bulletin URLs, named options and visible heading constraints",
        "pages": len(pages), "sections": len(nodes), "section_areas": dict(Counter(n["area"] for n in nodes)),
        "programs_with_subplans": sum(any(s["area"] == "Subplans" for s in p["sections"]) for p in pages),
        "subplan_roots": len(subplans), "distinct_subplan_titles": len({s["name"] for s in subplans}),
        "programs_with_course_list": sum(any(g["selector"]["type"] == "course"
                                            for s in p["sections"] for g in s.get("lists", [])) for p in pages),
        "subrules": dict(Counter(s["subrule"][0] for s in nodes if s.get("subrule"))),
        "course_lists": sum(g["selector"]["type"] == "course" for g in lists),
        "program_lists": sum(g["selector"]["type"] == "program" for g in lists),
        "course_selectors": dict(Counter(g["selector"]["mode"] for g in lists
                                         if g["selector"]["type"] == "course")),
        "course_bounds": sum("courses" in g["selector"] for g in lists),
        "unit_bounds": sum("units" in g["selector"] for g in lists),
        "joint_bounds": sum({"units", "courses"} <= g["selector"].keys() for g in lists),
        "course_member_forms": dict(Counter(r for r, _ in members)),
        "course_occurrences": len(codes), "distinct_course_codes": len({c for c, _ in codes}),
        "fixed_units": sum(v is not None and v[0] == v[1] for _, v in codes),
        "variable_units": sum(v is not None and v[0] != v[1] for _, v in codes),
        "no_units": sum(v is None for _, v in codes),
        "issues": dict(sum((Counter(p["issues"]) for p in pages), Counter())), "files": files,
    }


def build(cache, folder):
    require(not folder.exists() or not any(folder.iterdir()), "choose a new destination")
    rows = []
    for spec in sources():
        raw = (cache / (digest(spec["url"].encode()) + ".html")).read_bytes()
        require(digest(raw) == spec["sha256"], "directory and program source differ")
        rows.append({**spec, **parse(raw)})
    folder.mkdir(parents=True, exist_ok=True)
    write_shards(folder, "pages", rows)
    write_json(folder / "coverage.json", summarize(rows, seal(folder)))


def validate(p):
    lo = p["minimum_units"]
    require(0 < lo["program"] <= lo["university"], "invalid minimum units")
    nodes = {}
    numbered = set()
    placeholders = 0
    for i, s in enumerate(p["sections"], 1):
        parent = s["parent"]
        require(s["section"] == i and s["area"] in {"Requirements", "Honors", "Subplans"}, "region index")
        if parent is None:
            require(s["name"] and len(s["name"]) < 96, "region label")
        else:
            require(parent in nodes and nodes[parent]["area"] == s["area"], "unknown parent")
        nodes[i] = s
        if "subrule" in s:
            mode, threshold = s["subrule"]
            require((mode in {"all", "any"} and threshold is None) or
                    (mode == "min" and type(threshold) is int and threshold > 0), "bad quantifier")
        for g in s.get("lists", []):
            ordinal = g["list"]
            require(ordinal not in numbered and g["children"], "duplicate or empty list")
            numbered.add(ordinal)
            selector = g["selector"]
            require(selector["type"] in {"course", "program"} and
                    selector["mode"] in {"all", "any", "grade", "quantity", "enroll_any"}, "selector")
            require((selector["mode"] == "quantity") == bool({"courses", "units"} & selector.keys()),
                    "quantity missing or unexpected")
            for key in ("courses", "units"):
                if key in selector:
                    a, b = selector[key]
                    require(a >= 0 and (b is None or b >= a), "reversed limits")
            for mark, options in g["children"]:
                require(mark in {"all", "or", "pool", "one", "review"} and options, "member form")
                if mark != "review":
                    require((len(options) == 1) == (mark == "one"), "arity")
                for code, units in options:
                    if selector["type"] == "program":
                        require(PROGRAM.fullmatch(code) and units is None, "program in course list")
                    elif code is None:
                        placeholders += 1
                        require(mark in {"review", "pool"} and units is None, "placeholder treated as course")
                    else:
                        require(COURSE.fullmatch(code), "invalid Stanford number")
                        if units:
                            require(0 <= units[0] <= units[1], "course units")
    require(numbered == set(range(1, len(numbered) + 1)), "list ordinal gap")
    require(placeholders == p["issues"].get("placeholder", 0), "missing placeholder warning")


def verify(folder=RELEASE):
    pages = read_pages(folder)
    specs = list(sources())
    require(len(pages) == len(specs), "incomplete program coverage")
    for p, spec in zip(pages, specs):
        require(all(p[k] == v for k, v in spec.items()), "source mismatch")
        validate(p)
    result = summarize(pages, seal(folder))
    require(result == read_json(folder / "coverage.json"), "changed Stanford coverage")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=CACHE)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.out:
        build(args.cache, args.out)
    result = verify(args.out or RELEASE)
    if args.out:
        require(result == verify(), "normalized snapshot changed")
    print(packed(result))


if __name__ == "__main__":
    main()
