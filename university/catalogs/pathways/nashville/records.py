"""Versioned Vanderbilt evidence. Cross-check catalog and handbook, keep populations separate."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import date
from pathlib import Path

from ...model import digest, packed, read_json, read_rows, write_json, write_rows
from ...plans.collect import candidates
from ...verify import require
from ..westwood.proof import seal
from . import advising, blair, courses, peabody, source


RELEASE = Path(__file__).with_name("data")
SCHOOL = "vanderbilt.edu"
VERSION = "vanderbilt-specialized-v1"
SEAL = "5490417928b73aefa594b163a7d749c3b6aaffe799b9216d56dccaf10b5d68a2"
FILES = ("sources.json", "peabody.jsonl", "plans.jsonl", "checks.json", "catalog.jsonl",
         "handbook.json", "mentions.jsonl", "guidance.json")


def directory():
    items = {v["name"]: v for v in candidates(SCHOOL)}
    return {k: items[name] for k, name in {**blair.DEGREES, **peabody.NAMES, "ai": "AI Design and Practice"}.items()}


def programs():
    for k, row in directory().items():
        if k in blair.DEGREES:
            unit, edition, url = "Blair School of Music", "2026-27", source.PDFS["book"]
        elif k in peabody.NAMES:
            unit, edition, url = "Peabody College", "2025-26", source.PDFS["catalog25"]
        else:
            unit, edition, url = "College of Connected Computing", "fall_2027_earliest", source.AI
        yield {**row, "directory_url": row["url"], "url": url, "key": k, "curriculum_unit": unit,
               "edition": edition, "future_only": k == "ai"}


def sources(folder=RELEASE):
    return read_json(folder/"sources.json")


def load_paths(folder=RELEASE):
    yield from read_rows(folder/"plans.jsonl")


def requirements(folder=RELEASE):
    yield from read_rows(folder/"peabody.jsonl")


def catalog(folder=RELEASE):
    yield from read_rows(folder/"catalog.jsonl")


def guidance(folder=RELEASE):
    return read_json(folder/"guidance.json")


def handbook(folder=RELEASE):
    return read_json(folder/"handbook.json")


def support(folder=RELEASE):
    for row in programs():
        yield "evidence", row["program_id"], row["url"]
        if not row["future_only"]:
            yield "named_list", row["program_id"], row["url"]
    for p in load_paths(folder):
        years = {t["year"] for t in p["terms"] if any(x["codes"] and x["units"][1] > 0 for x in t["items"])}
        yield "sample", p["program_id"], p["url"]
        if years:
            yield "sample_with_year_code", p["program_id"], p["url"]
        if years == {1, 2, 3, 4}:
            yield "sample_with_four_year_codes", p["program_id"], p["url"]


def inspect_term(codes, *, earlier=(), season=None, folder=RELEASE):
    """Index clause references for a hypothetical term in the 2025–26 catalog.

    A reference match does not establish a grade, student status, or permission.
    Ambiguous and external-only clauses are kept for review. No pass/fail decision.
    """
    require(season in (None, "fall", "spring", "summer"), "unknown term")
    require(not isinstance(codes, str) and not isinstance(earlier, str), "use sequences of course IDs")
    current, previous = set(codes), set(earlier)
    table = {r["code"]: r["heading"] for r in catalog(folder)}
    for c in sorted(current):
        if not table.get(c):
            yield {"code": c, "state": "outside_extract" if c not in table else "no_exact_heading"}
            continue
        entry = table[c]
        matches = []
        for clause in entry["clauses"]:
            specific = clause.get("if_season")
            pool = {"same": current, "before": previous, "before_or_same": current | previous,
                    "exclude_prior": previous, "repeat_credit": previous, "no_credit_after": previous}
            terms = pool.get(clause["timing"], set())
            hits = sorted(terms.intersection(clause["any_of"]))
            if specific and season and season != specific:
                verdict = "other_season"
                hits = []
            elif (not clause["any_of"] or clause.get("review") or clause.get("if_structure") or
                  clause.get("if_program") or clause.get("external") or clause.get("grade_min") or
                  specific and season is None):
                verdict = "review"
            elif clause["timing"] in ("exclude_prior", "repeat_credit", "no_credit_after"):
                verdict = "prior_match_review" if hits else "no_prior_reference"
            else:
                verdict = "code_seen" if hits else "no_code_in_supplied_sets"
            matches.append({"clause": clause, "status": verdict, "matches": hits})
        yield {"code": c, "page": entry["page"], "state": "reference_only", "edition": "2025-26",
               "tags": entry["tags"], "clauses": matches}


def checks(plans, reqs, index):
    h = next(r for r in reqs if r["key"] == "hod")
    rows = [x for g in h["groups"] for x in g["rows"] if x["codes"] == ["HOD 4949"]]
    found = next(d["heading"] for d in index if d["code"] == "HOD 4949")
    program, course = rows[0], found
    discrepancy = {"code": "HOD 4949", "requirement": [program["page"], program["line"], program["units"]],
                   "catalog": [course["page"], course["line"], course["units"]]}
    return {"blair": [blair.audit(p) for p in plans], "peabody": [discrepancy],
            "no_exact_heading": [r["code"] for r in index if r["heading"] is None]}


def manifest(folder):
    src = sources(folder)
    date.fromisoformat(src["reviewed"])
    require({k: v["url"] for k, v in src["inputs"].items()} == {**source.PDFS, "ai": source.AI}, "inputs")
    require(all(len(x["sha256"]) == 64 for x in src["inputs"].values()), "source digest")
    admission = {r["key"]: r for r in programs()}
    plans, reqs = list(load_paths(folder)), list(requirements(folder))
    guide, music = guidance(folder), handbook(folder)
    require(guide["ai"]["future_only"] and guide["ai"]["calculated_total"] == 39, "AI credits")
    require(guide["premed"] == advising.premed() and guide["owen"]["key"] is None, "guidance")
    require(music["rules"] == blair.rules() and len(music["rotation"]) == 22, "Blair records")
    require([v["key"] for v in reqs] == list(peabody.NAMES), "Peabody coverage")
    require([v["id"] for v in plans] == [k for k in blair.BOUNDS if k != "owen"], "Blair coverage")
    for p in reqs+plans:
        row = admission[p["key"]]
        require(all(p[k] == row[k] for k in ("program_id", "url", "edition", "unit_ids", "school_id")), "source join")
    for r in reqs:
        k = r["key"]
        require(all(r[f] == value for f, value in peabody.rules()[k].items()), "Peabody rules")
        require([g["area"] for g in r["groups"]] == [v[0] for v in peabody.GROUPS[k]], "area count")
        for group, spec in zip(r["groups"], peabody.GROUPS[k]):
            coords = [(n, i) for n, first, last in spec[3:] for i in range(first, last+1)]
            require([(r["page"], r["line"]) for r in group["rows"]] == coords, "transcription")
    for p in plans+[guide["owen"]]:
        page, first, last, key = blair.BOUNDS[p["id"]]
        require(key == p["key"] and page == p["page"], "handbook page")
        for j, term in enumerate(p["terms"]):
            require((term["year"], term["season"]) == (j//2+1, blair.SEASONS[j % 2]), "term band")
            for cell in term["items"]+term["specific_area"]:
                require(first <= cell["y"] <= last, "cell position")
                if cell["codes"]:
                    require(cell["kind"] in ("named", "ordered", "one_of"), "loose mention")
    index = list(catalog(folder))
    targets = courses.targets(reqs, plans)
    require([(r["code"], r["roles"]) for r in index] == [(k, sorted(targets[k])) for k in sorted(targets)], "targets")
    headings = {r["code"]: r["heading"] for r in index if r["heading"]}
    clauses = {code: item["clauses"] for code, item in headings.items() if item["clauses"]}
    require(clauses == courses.clauses(), "predicate drift")
    audited = checks(plans, reqs, index)
    require(audited == read_json(folder/"checks.json"), "handbook arithmetic")
    terms = [t for p in plans for t in p["terms"]]
    values = [x for t in terms for x in t["items"]]
    extras = [x for t in terms for x in t["specific_area"]]
    audits = [t for p in audited["blair"] for t in p["terms"]]
    groups = [g for p in reqs for g in p["groups"]]
    cells = [x for g in groups for x in g["rows"]]
    weights = list(read_rows(folder/"mentions.jsonl"))
    claims = list(support(folder))
    summary = {
        "admission_rows": len(admission), "future_only": sum(r["future_only"] for r in admission.values()),
        "peabody": {"programs": len(reqs), "groups": len(groups), "rows": len(cells),
                    "row_modes": dict(Counter(x["mode"] for x in cells)),
                    "unique_codes": len({c for x in cells for c in x["codes"]})},
        "blair": {"programs": len({r["program_id"] for r in plans}), "plans": len(plans), "terms": len(terms),
                  "slots": len(values), "area_supplement": len(extras),
                  "zero_credit_cells": sum(x["units"] == [0, 0] for x in values+extras),
                  "kinds": dict(Counter(x["kind"] for x in values+extras)),
                  "course_cells": sum(bool(x["codes"]) for x in values+extras),
                  "unique_codes": len({c for x in values+extras for c in x["codes"]}),
                  "arithmetic": dict(Counter(t["arithmetic"] for t in audits)),
                  "first_year_order": dict(Counter(t["year_one_music_history"]["status"]
                                                   for t in audits if t["year"] == 1)),
                  "checklist_lines": len(weights), "historical_rotation": len(music["rotation"])},
        "catalog": {"targets": len(index), "headings": len(headings), "no_match": len(index)-len(headings),
                    "headings_with_clauses": len(clauses), "clauses": sum(map(len, clauses.values())),
                    "timing": dict(Counter(x["timing"] for v in clauses.values() for x in v)),
                    "by_role": {role: {"codes": sum(role in r["roles"] for r in index),
                                       "headings": sum(role in r["roles"] and r["code"] in headings for r in index)}
                                for role in ("peabody", "blair_older_catalog_lookup")}},
        "non_degree_or_crossover": {"premed_columns": len(guide["premed"]["columns"]),
                                    "owen_terms": len(guide["owen"]["terms"])},
        "directory": {m: len({pid for metric, pid, url in claims if m == metric}) for m in sorted({q[0] for q in claims})},
    }
    return {"version": VERSION, "school_id": SCHOOL, "reviewed": src["reviewed"], "summary": summary,
            "directory_digest": digest(packed(admission).encode()), "files": {n: seal(folder/n) for n in FILES}}


def publish(raw, folder, reviewed):
    import pymupdf

    date.fromisoformat(reviewed)
    require(not folder.exists(), "new output directory required")
    inputs = {}
    documents = {}
    for k, u in source.PDFS.items():
        data = (raw/(k+".pdf")).read_bytes()
        documents[k] = pymupdf.open(stream=data, filetype="pdf")
        inputs[k] = {"url": u, "pages": len(documents[k]), "sha256": digest(data)}
    ai_text = source.fetch.load(raw, source.AI)
    inputs["ai"] = {"url": source.AI, "sha256": digest(ai_text)}
    book = documents["book"]
    plans = [blair.grid(book, k) for k in blair.BOUNDS if k != "owen"]
    peabs = list(peabody.build(documents["catalog25"]))
    admission = {r["key"]: r for r in programs()}
    for p in plans+peabs:
        p.update({k: admission[p["key"]][k] for k in ("program_id", "school_id", "unit_ids", "url")})
    catalog_rows = list(courses.definitions(documents["catalog25"], courses.targets(peabs, plans)))
    guide = {"ai": {**advising.ai(ai_text), "program_id": admission["ai"]["program_id"]},
             "owen": {**blair.grid(book, "owen"), "program_id": None, "url": source.PDFS["book"]},
             "premed": advising.check_premed(documents["premed"][0])}
    music = {"rules": blair.rules(), "rotation": blair.rotation(documents["schedule"][0])}
    mentions = list(blair.checklist(book))
    for doc in documents.values():
        doc.close()
    folder.mkdir(parents=True)
    write_json(folder/"sources.json", {"reviewed": reviewed, "inputs": inputs, "index": source.INDEX})
    write_json(folder/"guidance.json", guide)
    write_json(folder/"handbook.json", music)
    write_rows(folder/"mentions.jsonl", mentions)
    write_rows(folder/"catalog.jsonl", catalog_rows)
    write_rows(folder/"peabody.jsonl", peabs)
    write_rows(folder/"plans.jsonl", plans)
    write_json(folder/"checks.json", checks(plans, peabs, catalog_rows))
    write_json(folder/"coverage.json", manifest(folder))
    return seal(folder/"coverage.json")


def verify(folder=RELEASE):
    path = folder/"coverage.json"
    require(seal(path) == SEAL and read_json(path) == manifest(folder), "release checksum")
    return read_json(path)["summary"]


def progress_rows():
    yield {"school_id": SCHOOL, "term": "separate_2025-26_2026-27_and_future_2027",
           "scenario_id": "vanderbilt_catalog_context", "run_id": VERSION, "evidence_type": "real_partial",
           "status": "reference_only", "coverage": verify(),
           "blocker": "different_editions_and_unresolved_credit_and_sequence_conflicts",
           "artifact_path": "university/catalogs/pathways/nashville/data/coverage.json"}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--raw", type=Path)
    cli.add_argument("--out", type=Path)
    cli.add_argument("--reviewed")
    args = cli.parse_args()
    if any((args.raw, args.out, args.reviewed)):
        require(all((args.raw, args.out, args.reviewed)), "need --raw --out --reviewed")
        print(publish(args.raw, args.out, args.reviewed))
    else:
        print(packed(verify()))
