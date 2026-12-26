"""Hyde Park undergraduate options. Public menu and educational samples only."""
from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

from ...model import digest, packed, read_json, write_json, write_rows
from ...verify import require
from . import menu, project, rules
from .examples import FIRST, GENERAL, load_paths, supply, term_options
from .menu import RELEASE, SCHOOL, ACCESSED, VERSION

SEAL = "e4801ac9608e7e299da38d48273fac258165a232f05f20cea0495521e9288d48"
CORE_REVIEW = {
    "Astrophysics": [28], "Biological Chemistry": [29, 46], "Biological Sciences": [30, 47],
    "Chemistry": [31], "Climate and Sustainable Growth": [32, 48], "Computational and Applied Mathematics": [33],
    "Computer Science": [34], "Environmental Science": [35, 49], "Geophysical Sciences": [36, 50],
    "History, Philosophy, and Social Studies of Science and Medicine": [37],
    "Mathematics": [38], "Molecular Engineering": [39, 51], "Neuroscience": [40, 52], "Physics": [41],
}
FIRST_REVIEW = {
    "Political Science": [21], "History": [21], "Sociology": [21], "Chemistry": [36], "Physics": [36],
    "Molecular Engineering": [36], "Mathematics": [37], "Computer Science": [37, 38, 56],
    "Statistics": [38], "Biological Sciences": [39, 49, 50], "Economics": [55], "Data Science": [57],
}


def programs(folder=RELEASE):
    selectors = menu.mapping(folder)
    source = {r["name"]: r for r in project.panels(folder)}
    for title, ref in menu.catalog().items():
        pid = ref["program_id"]
        selector = selectors.get(pid)
        panel = source.get(title)
        review = []
        for key, manual in [(GENERAL, CORE_REVIEW), (FIRST, FIRST_REVIEW)]:
            if title in manual:
                review.append({"source": source[key]["url"], "lines": manual[title],
                               "scope": "BS_only" if (title, key) == ("Computer Science", GENERAL) else "review"})
        evidence = [menu.SOURCE] if selector else []
        if panel:
            evidence.append(panel["url"])
        evidence += [r["source"] for r in review]
        require(evidence, "unobserved ID")
        yield {**ref, "selector": selector, "program_section": panel, "advising": review,
               "evidence": evidence, "named": bool(panel and panel["named"]),
               "reviewed_fragment": rules.FRAGMENTS.get(title), "status": "partial_public_reference"}


def support(folder=RELEASE):
    for p in programs(folder):
        for url in p["evidence"]:
            yield "evidence", p["program_id"], url
        if p["named"]:
            yield "named_list", p["program_id"], p["program_section"]["url"]
    for path in load_paths(folder):
        for pid in path["program_ids"]:
            yield "sample", pid, path["url"]
            if any(t["year"] and any(s["codes"] for s in t["items"]) for t in path["terms"]):
                yield "sample_with_year_code", pid, path["url"]


def _seal(path):
    return digest(path.read_bytes().replace(b"\r\n", b"\n"))


def manifest(folder=RELEASE):
    original = list(programs(folder))
    selector = menu.load(folder)
    rows = selector["rows"]
    links = menu.mapping(folder)
    parts = list(project.panels(folder))
    templates = load_paths(folder)
    sections = list(supply(folder))
    non_major = [path for path in templates if path["guidance_only"]]
    term_rows = [p for p in templates if p["source"] == FIRST]
    domain = {r["program_id"] for r in original}
    require(len(domain) == 58 and links.keys() <= domain and len(links) == 57, "selector adjustment")
    require(len(rows) == 82 and dict(Counter(t for r in rows for t in r["types"])) == selector["selector_tags"],
            "selector tags")
    require({r["name"] for r in original if not r["selector"]} == {"Archaeology"}, "missing menu")
    require(set(rules.FRAGMENTS) <= {p["name"] for p in parts}, "unlinked conditions")
    require(all(r["url"].startswith("https://") and ".uchicago.edu/" in r["url"] for r in parts), "source URL")
    require(len({p["id"] for p in templates}) == len(templates), "duplicate template")
    require(all(p["program_ids"] == [] for p in non_major), "ungrouped examples")
    require(all(sum(it["units"] for it in p["terms"][0]["items"]) == 1100
                for p in templates if p["source"] == rules.SALC), "SALC units")
    require(all(r["code"] == "CMSC 14100" and set(r["prerequisites"]["codes"]) == {"MATH 15100", "MATH 13100"}
                for r in sections), "intro CS join")
    field_rows = [row for p in parts for row in p["fields"]]
    observed = {}
    for metric, pid, url in support(folder):
        require(pid in domain and url.startswith("https://"), "outside directory")
        observed.setdefault(metric, set()).add(pid)
    summary = {
        "directory_ids": len(domain), "page_reported": [selector["page_majors"], selector["page_minors"]],
        "menu_rows": len(rows), "menu_tags": selector["selector_tags"],
        "menu_links": dict(Counter(i["relation"] for i in links.values())),
        "menu_major_titles_without_old_id": [r["title"] for r in rows if not r["directory"] and "Major" in r["types"]],
        "source_windows": len(parts), "indexed_pages": len({r["url"] for r in parts}),
        "program_specific_windows": sum(bool(r["program_section"]) for r in original),
        "selector_only": [r["name"] for r in original if r["selector"] and len(r["evidence"]) == 1],
        "ids_with_advising": sum(bool(r["advising"]) for r in original),
        "reviewed_program_fragments": len(rules.FRAGMENTS), "projected_rows": len(field_rows),
        "direct_course_labels": len({c for row in field_rows for c in row[1]}),
        "distinct_program_ids": {metric: len(s) for metric, s in observed.items()} | {"sample_with_four_year_codes": 0},
        "templates": len(templates), "guidance_only": len(non_major),
        "first_quarter": len(term_rows), "first_quarter_with_major": len(term_rows) - len(non_major),
        "possible_major_links": sum(len(p["program_ids"]) for p in term_rows),
        "first_quarter_slots": sum(len(p["terms"][0]["items"]) for p in term_rows),
        "first_quarter_distinct_codes": len({c for p in term_rows for it in p["terms"][0]["items"] for c in it["codes"]}),
        "load_only_examples": 0, "joined_sections": len(sections),
        "lab_row_occurrences": sum(len(r["labs"]) for r in sections),
        "climate_four_row_choices": {t: sum(1 for _ in rules.climate_choices(t, folder))
                                      for t in ("science", "policy", "finance")},
    }
    return {"version": VERSION, "school_id": SCHOOL, "accessed": ACCESSED, "term": "mixed_editions",
            "status": "real_partial_reference_only", "source": menu.SOURCE,
            "files": {name: _seal(folder / name) for name in ("menu.json", project.FIELDS)}
                     | {"sources.json": _seal(project.SOURCE)},
            "directory_sha256": digest(packed(original).encode()), "summary": summary,
            "field_columns": ["line", "direct_labels", "range_starts_and_ends", "mentions",
                              "course_count_mentions", "unit_mentions"],
            "review_lines": {FIRST: FIRST_REVIEW, GENERAL: CORE_REVIEW}, "guidance": rules.CORE,
            "conditions": rules.FRAGMENTS, "examples": templates,
            "supply": {"source": "../chicago/data/sections.jsonl", "scenario": "Autumn 2026 label check only",
                       "rows": [{"section": r["section"], "row": r["row"], "templates": r["example_ids"]}
                                for r in sections], "join_sha256": digest(packed(sections).encode())}}


def verify(folder=RELEASE):
    path = folder / "coverage.json"
    require(_seal(path) == SEAL, "manifest checksum")
    report = manifest(folder)
    require(read_json(path) == report, "changed examples or sources")
    return report["summary"]


def progress_rows():
    yield {"school_id": SCHOOL, "term": "mixed_editions", "scenario_id": "hydepark_major_guidance",
           "run_id": VERSION, "evidence_type": "real_partial", "status": "reference_only",
           "coverage": read_json(RELEASE / "coverage.json")["summary"],
           "blocker": "review_only_menu_counts_differ_and_first_quarter_examples_do_not_imply_enrollment",
           "artifact_path": "university/catalogs/pathways/hydepark/coverage.json"}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--from-index", type=Path)
    cli.add_argument("--out", type=Path)
    cli.add_argument("--name")
    args = cli.parse_args()
    if args.from_index:
        if not args.out:
            cli.error("--out required")
        args.out.mkdir(parents=True, exist_ok=False)
        write_rows(args.out / project.FIELDS, list(project.rebuild(args.from_index)))
        write_json(args.out / "menu.json", menu.load())
        write_json(args.out / "coverage.json", manifest(args.out))
    elif args.out:
        require(not args.out.exists(), "choose a new path")
        write_json(args.out, manifest())
    elif args.name:
        for row in programs():
            if args.name.lower() in row["name"].lower():
                print(packed(row))
    else:
        print(packed(verify()))
