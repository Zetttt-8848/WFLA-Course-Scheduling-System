"""CMU admission labels, 2026–27 specializations and six historical language-major sheets."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import date
from pathlib import Path

from ...model import digest, packed, read_json, read_rows, write_json, write_rows
from ...plans.collect import candidates
from ...verify import require
from ..westwood.proof import seal
from . import checks, extract, languages, source


RELEASE = Path(__file__).with_name("data")
SCHOOL = "cmu.edu"
VERSION = "cmu-pittsburgh-26-v1"
SEAL = "beefd167d7c2bc926b3a67f5a79bc882463855698bcdbb6b0984e9e9754a320e"


def directory():
    items = {v["name"]: v for v in candidates(SCHOOL)}
    return {k: items[name] for k, name in extract.TITLES.items()}


def sources(folder=RELEASE):
    return read_json(folder/"sources.json")


def load_paths(folder=RELEASE):
    yield from read_rows(folder/"plans.jsonl")


def policies(folder=RELEASE):
    return read_json(folder/"rules.json")


def observations(folder=RELEASE):
    return read_json(folder/"checks.json")


def programs(folder=RELEASE):
    rows = directory()
    info = sources(folder)
    for k, row in rows.items():
        if k == "winds":
            continue
        if k in extract.MUSIC:
            key, mode = "music", "bfa_specialty"
        elif k in languages.CONTINUING:
            key, mode = "languages", "ba_concentration_and_2024_major"
        elif k == "fra":
            key, mode = None, "2024_major_only"
        else:
            key = k
            mode = {"neuro": "optional_bs_track", "stats": "exact_admissions_anchor",
                    "irps": "official_program_rename"}[k]
        yield {**row, "directory_url": row["url"], "mode": mode,
               "url": info["catalog"][key]["url"] if key else source.PDFS[k],
               "keys": [k, "winds"] if k == "strings" else [k]}


def support(folder=RELEASE):
    for p in programs(folder):
        for metric in ("evidence", "named_list"):
            yield metric, p["program_id"], p["url"]
            k = p["keys"][0]
            if k in languages.CONTINUING:
                yield metric, p["program_id"], source.PDFS[k]
    for p in load_paths(folder):
        years = {t["year"] for t in p["terms"] if any(x["codes"] for x in t["items"])}
        yield "sample", p["program_id"], p["url"]
        if years:
            yield "sample_with_year_code", p["program_id"], p["url"]
        if years == {1, 2, 3, 4}:
            yield "sample_with_four_year_codes", p["program_id"], p["url"]


def term_options(year, season, *, key=None, folder=RELEASE):
    require(year in range(1, 5) and season in ("fall", "spring"), "semester")
    for p in load_paths(folder):
        if key is not None and p["id"] != key:
            continue
        for t in p["terms"]:
            if (t["year"], t["season"]) == (year, season):
                for option in checks.term_options(t):
                    yield {"id": p["id"], "year": year, "season": season, "table": t["table"],
                           "column": t.get("column"), "program_id": p["program_id"], "url": p["url"], **option}


def fixed_rules():
    return {
        "ba": languages.main_rules(),
        "index_only": languages.archived_ams(),
        "irps": {"former_before": "summer_2023", "name_change_source": source.CMIST,
                 "units": {"political_science": 45, "methods": 27, "language": 9, "electives": 54, "seminar": 9},
                 "language": {"modern_non_english_min": "intermediate_II", "terms_if_elementary_I": 4,
                              "advanced_if_placed_at_or_above_intermediate_II": True},
                 "electives": {"min_84_courses": 4, "min_84_units": 36},
                 "junior_spring_off_campus": "encouraged_not_fixed"},
        "stats": {"recommended_by_first_year": ["calculus_requirement", "36-200"],
                  "before": {"36-401": ["linear_algebra"]},
                  "minimum_for_prerequisite": {"36-235": "C", "36-236": "C", "36-401": "C"},
                  "substitutions": {"36-235": ["36-218", "36-219", "36-225", "15-259", "21-325"],
                                    "36-236": ["36-226", "36-326"]},
                  "before_or_same_term": {"36-46x": "36-401", "36-47x": "36-401"},
                  "concentration": {"approval": True, "units": 36,
                                    "additional_major_exempt": True, "other_program_review_needed": True}},
        "neuro": {"scope": "Pittsburgh BS Biological Sciences", "tracks_optional": True, "tracks_max": 2,
                  "table": 11, "first_block": {"rows": [2, 3, 4], "min_courses": 2},
                  "second_block": {"rows_inclusive": [6, 17], "count_options": [2, 3]},
                  "total_courses": 5, "max_100_level_units": 9, "research_if_approved": "03-445",
                  "research_semester_units_min": 9, "exclude_qatar_footnote": True,
                  "slash_codes": "literal_no_equivalence_or_graduate_eligibility_assumed"},
        "excluded_from_support": {
            "Applied Multilingual Studies": "indexed_historical_text_no_live_pdf",
            "Social and Political History": "no_current_name_match_bha_concentration_insufficient",
            "Global Studies": "no_current_name_match_bha_concentration_insufficient",
            "Environmental Policy": "different_additional_major_in_catalog",
            "Mathematical and Statistical Sciences": "broad_intercollege_anchor_no_exact_curriculum_match",
        },
    }


def catalog_tables(key):
    """Use the published course tables by reference, avoiding duplicate payloads."""
    require(key in source.PAGES, "unknown catalog page")
    page = source.catalog()[key]
    if key == "neuro":
        return [page["tables"][10]]
    return page["tables"]


def reports(plans):
    return {"curricula": [checks.audit(p) for p in plans],
            "temporal": [checks.statistics_order(p) for p in plans if p["key"] == "stats"]}


def manifest(folder):
    plans = list(load_paths(folder))
    info = sources(folder)
    rules = policies(folder)
    admission = directory()
    date.fromisoformat(info["reviewed"])
    raw = source.catalog()
    require({k: {name: v[name] for name in ("url", "accessed", "sha256")} for k, v in raw.items()} ==
            info["catalog"], "source changed")
    require(set(info["supporting"]) == {"music", "cmist", "stats", "neuro", "lcal", "cfa"},
            "anchor coverage")
    require(all(rules.get(k) == v for k, v in fixed_rules().items()), "academic rules")
    require({h["key"] for h in rules["historical"]} == set(source.PDFS), "missing language handout")
    require(len(rules["matrix"]) == 10 and {t["track"] for t in rules["matrix"]} >= set(languages.CONTINUING.values()),
            "concentration set")
    for h in rules["historical"]:
        require(h["program_id"] == admission[h["key"]]["program_id"] and h["url"] == source.PDFS[h["key"]],
                "2024 directory mapping")
        require([sum(g["units"][j] for g in h["groups"]) for j in (0, 1)] == h["units"], "2024 units")
    for p in plans:
        k = p["key"]
        item = admission[k]
        require(p["program_id"] == item["program_id"] and p["unit_ids"] == item["unit_ids"], "plan crosswalk")
        require(p["url"] == info["catalog"]["music" if k in extract.MUSIC else k]["url"], "plan source")
    require(reports(plans) == observations(folder), "arithmetic or branch drift")
    claims = list(support(folder))
    current = {pid for m, pid, u in claims if m == "evidence" and u.startswith("https://coursecatalog.")}
    slots = [x for p in plans for t in p["terms"] for x in t["items"]]
    terms = [t for p in plans for t in p["terms"]]
    stats = {"catalog_pages": len(raw), "supporting_pages": len(info["supporting"]),
             "current_ids": len(current), "historical_major_pdfs": len(rules["historical"]),
             "historical_only_ids": len({h["program_id"] for h in rules["historical"]}-current),
             "language_concentrations": len(rules["matrix"]), "plans": len(plans), "terms": len(terms),
             "slots": len(slots), "kinds": dict(Counter(x["kind"] for x in slots)),
             "positions_with_units": sum(x["units"] is not None for x in slots),
             "course_mentions": sum(len(x["codes"]) for x in slots),
             "distinct_codes": len({code for x in slots for code in x["codes"]}),
             "single_term_options": sum(1 for t in terms for option in checks.term_options(t)),
             "mismatch_with_term_header": sum(t["stated"] is not None and
                 sum(x["units"] for x in t["items"]) != t["stated"] for t in terms),
             "remaining": len(rules["excluded_from_support"]),
             "directory": {m: len({pid for metric, pid, url in claims if metric == m}) for m in sorted({q[0] for q in claims})}}
    require(len(admission) == 13 and stats["directory"]["evidence"] == 12, "directory cardinality")
    return {"version": VERSION, "school_id": SCHOOL, "reviewed": info["reviewed"], "summary": stats,
            "directory_digest": digest(packed(admission).encode()), "catalog_digest": digest(packed(raw).encode()),
            "files": {n: seal(folder/n) for n in ("sources.json", "rules.json", "plans.jsonl", "checks.json")}}


def publish(raw, cache, folder, reviewed):
    date.fromisoformat(reviewed)
    require(not folder.exists(), "new output directory required")
    inv = directory()
    data = extract.project(raw, cache, inv)
    plans = data.pop("plans")
    for p in plans:
        k = p["key"]
        p.update(school_id=SCHOOL, program_id=inv[k]["program_id"], unit_ids=inv[k]["unit_ids"],
                 url=data["catalog"]["music" if k in extract.MUSIC else k]["url"], edition="2026-27")
    rules = {**fixed_rules(), "historical": data.pop("historical"), "matrix": data.pop("matrix")}
    for h in rules["historical"]:
        h["program_id"] = inv[h["key"]]["program_id"]
    folder.mkdir(parents=True, exist_ok=False)
    write_rows(folder/"plans.jsonl", plans)
    write_json(folder/"checks.json", reports(plans))
    write_json(folder/"rules.json", rules)
    write_json(folder/"sources.json", {"reviewed": reviewed, **data})
    write_json(folder/"coverage.json", manifest(folder))
    return seal(folder/"coverage.json")


def verify(folder=RELEASE):
    path = folder/"coverage.json"
    require(seal(path) == SEAL and read_json(path) == manifest(folder), "release checksum")
    return read_json(path)["summary"]


def progress_rows():
    yield {"school_id": SCHOOL, "term": "2026-27_and_separate_2024_language_requirements",
           "scenario_id": "cmu_undergraduate_context", "run_id": VERSION, "evidence_type": "real_partial",
           "status": "reference_only", "coverage": read_json(RELEASE/"coverage.json")["summary"],
           "blocker": "changed_admission_labels_and_no_actual_registration_evidence",
           "artifact_path": "university/catalogs/pathways/pittsburgh/data/coverage.json"}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--raw", type=Path)
    cli.add_argument("--cache", type=Path)
    cli.add_argument("--out", type=Path)
    cli.add_argument("--reviewed")
    args = cli.parse_args()
    if any((args.raw, args.cache, args.out, args.reviewed)):
        require(all((args.raw, args.out, args.reviewed)), "need --raw --out --reviewed")
        print(publish(args.raw, args.cache or args.raw, args.out, args.reviewed))
    else:
        print(packed(verify()))
