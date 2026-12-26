"""Read and verify undergraduate University of Illinois Urbana-Champaign catalog fields."""
from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

from . import parse, proof, sequence
from .parse import SCHOOL, EDITION, HOST, VERSION
from ...model import digest, packed, read_json, write_json
from ...verify import require

RELEASE = Path(__file__).with_name("data")
SEAL = "f4d1fb4ae5eb4b27c3ef8a2a43613f154c7827469964affc0a36d93a3f7e5621"


def match(directory, source):
    """Keep explicit collisions out of identifier-level evidence."""
    name, degree, title = directory["name"], directory["degree"], source["title"]
    if (name, degree) == ("Urban Planning", "BS + MFA"):
        return "inconsistent_MFA"
    if name == "Agricultural & Biological Engineering Sciences":
        return "dual_degree_review"
    if source["url"] == directory["url"]:
        return "direct"
    if proof.canonical(source["url"]) == proof.canonical(directory["url"]):
        return "normalized"
    require(source["url"].startswith(proof.canonical(directory["url"])) and ":" in title, "variant identity")
    return "track"


def pages(folder=RELEASE):
    by_url = {proof.canonical(url): pp for url, pp in proof.directories().items()}
    seen = set()
    for src in proof.load(folder):
        url = proof.canonical(src["url"])
        require(url not in seen and url.startswith(HOST) and "?" not in url and "#" not in url, "duplicate page")
        seen.add(url)
        owners = by_url.get(url)
        if owners is None:
            owners, = [group for k, group in by_url.items() if url.startswith(k)]
        second = src["rules_source"] or src
        require(proof.canonical(second["url"]) == url and src["title"] == second["title"], "two editions")
        require(src["title"] and "@" not in src["title"], "page title")
        for hit in (src, second):
            require(hit["via"].startswith(HOST) and hit["profile"] in proof.QUERIES, "source metadata")
        main = sequence.parse(src["fields"])
        rules = main["rules"] if second is src else sequence.parse(second["fields"])["rules"]
        labels = sorted({code for r in rules for code in r["codes"]})
        linked, withheld = [], []
        for d in owners:
            method = match(d, src)
            owner = {k: d[k] for k in ("name", "program_id", "unit_ids", "degree", "url")}
            owner["method"] = method
            (linked if method in {"direct", "normalized", "track"} else withheld).append(owner)
        for i, p in enumerate(main["plans"], 1):
            p["id"] = url + "#grid-" + str(i)
            t = p["terms"]
            pairs = [(s["year"], s["semester"]) for s in t if s["year"] and s["semester"]]
            p["repeated_label"] = len(set(pairs)) < len(pairs)
            p["missing_term_labels"] = any(not s["year"] or s["semester"] is None for s in t)
            p["hours_checked"] = (p["sample"] and p["balance"] == "exact" and not p["fragments"]
                                  and not p["unplaced"] and all(s["balance"] == "exact" for s in t))
        yield {"school_id": SCHOOL, "term": EDITION, "accessed": parse.REVIEW, "url": src["url"],
               "title": src["title"], "profile": src["profile"], "rules_profile": second["profile"],
               "rules_url": second["url"], "rules": rules, "labels": labels, "named": len(labels) >= 2,
               "plans": main["plans"], "owners": linked, "withheld": withheld}


def programs(folder=RELEASE):
    """Iterate through the original 194 IDs including explicit nonmatches."""
    records = {}
    for d in proof.directories().values():
        for p in d:
            records[p["program_id"]] = {**{k: p[k] for k in (
                "school_id", "name", "degree", "program_id", "unit_ids", "url")}, "variants": [], "excluded": []}
    for page in pages(folder):
        for key, output in (("owners", "variants"), ("withheld", "excluded")):
            for d in page[key]:
                v = {k: page[k] for k in ("url", "title", "rules_url", "labels", "named")}
                v["method"] = d["method"]
                if output == "variants":
                    v["samples"] = [p["id"] for p in page["plans"] if p["sample"]]
                records[d["program_id"]][output].append(v)
    for d in proof.directories()[proof.INDIVIDUAL]:
        records[d["program_id"]]["variants"].append({**proof.SPECIAL, "method": "numeric_only",
            "rules_url": proof.INDIVIDUAL, "labels": [], "named": False, "samples": []})
    return list(records.values())


def load_paths(folder=RELEASE):
    """Yield each observed sample once even where the school lists it under multiple IDs."""
    for page in pages(folder):
        for p in page["plans"]:
            if p["sample"]:
                yield {**{k: page[k] for k in ("school_id", "term", "accessed", "title", "url", "profile")},
                       "program_ids": [o["program_id"] for o in page["owners"]],
                       "withheld": page["withheld"], **p}


def term_options(year, semester, *, program_id=None, exact_hours=False, folder=RELEASE):
    """Return unambiguous, explicitly timed curriculum terms, without a fall/spring assumption."""
    require(type(year) is int and 1 <= year <= len(parse.ORDINALS), "year")
    require((type(semester) is int and semester in (1, 2)) or semester in ("summer", "fall", "spring"), "semester")
    if program_id is not None:
        require(any(d["program_id"] == program_id for pp in proof.directories().values() for d in pp),
                "unknown directory ID")
    for p in load_paths(folder):
        if not p["program_ids"] or (program_id is not None and program_id not in p["program_ids"]):
            continue
        if exact_hours and not p["hours_checked"]:
            continue
        matches = [t for t in p["terms"] if (t["year"], t["semester"]) == (year, semester)]
        if len(matches) == 1:
            yield {k: p[k] for k in ("id", "url", "title", "term", "program_ids", "profile", "hours_checked")} | {
                "track": p.get("track"), **matches[0]}


def stats(folder):
    sources = list(pages(folder))
    directory = programs(folder)
    paths = list(load_paths(folder))
    cohorts = {r["program_id"] for r in directory if r["variants"]}
    attached = [p for p in paths if p["program_ids"]]
    used = {i for p in attached for i in p["program_ids"]}
    coded = {i for p in attached if p["years_with_codes"] for i in p["program_ids"]}
    four = {i for p in attached if {1, 2, 3, 4} <= set(p["years_with_codes"]) for i in p["program_ids"]}
    terms = [t for p in paths for t in p["terms"]]
    items = [r for t in terms for r in t["items"]]
    require(four <= coded <= used <= cohorts, "unsound coverage")
    gaps = []
    for row in directory:
        pid = row["program_id"]
        if pid in used:
            continue
        reason = ("no_sample_in_hit" if row["variants"] else
                  "review_directory_mapping" if row["excluded"] else "no_matching_projection")
        gaps.append({"id": pid, "name": row["name"], "degree": row["degree"], "directory": row["url"],
                     "reason": reason})
    return {
        "primary": len(directory), "directory_urls": len(proof.directories()), "table_pages": len(sources),
        "numeric_only_pages": 1,
        "track_pages": sum(any(o["method"] == "track" for o in r["owners"]) for r in sources),
        "shared_pages": sum(len(r["owners"]) > 1 for r in sources),
        "ids": len(cohorts), "unmatched": len(directory)-len(cohorts),
        "named_ids": sum(any(v["named"] for v in p["variants"]) for p in directory),
        "sample_ids": len(used), "ids_with_year_code": len(coded), "ids_with_first_four": len(four),
        "sample_grids": len(paths), "grids_with_directory_support": len(attached),
        "year1_to_4_regular_grids": sum(p["regular_eight"] for p in paths),
        "with_complete_hour_check": sum(p["hours_checked"] for p in paths),
        "samples_with_missing_term_labels": sum(p["missing_term_labels"] for p in paths),
        "samples_with_duplicate_labels": sum(p["repeated_label"] for p in paths),
        "terms": len(terms), "items": len(items), "coded_items": sum(bool(r["codes"]) for r in items),
        "item_relations": dict(Counter(r["kind"] for r in items)),
        "sample_codes": len({c for row in items for c in row["codes"]}),
        "rule_rows": sum(len(p["rules"]) for p in sources),
        "rule_codes": len({c for p in sources for c in p["labels"]}),
        "term_balances": dict(Counter(t["balance"] for t in terms)),
        "sample_balances": dict(Counter(p["balance"] for p in paths)),
        "year_positions": dict(Counter(str(t["year"] or "unspecified") for t in terms)),
    }, gaps


def manifest(folder=RELEASE):
    summary, gaps = stats(folder)
    return {"schema": VERSION, "school": SCHOOL, "term": EDITION, "accessed": parse.REVIEW,
            "status": "real_partial_reference_only", "mode": "public_catalog_index",
            "source_sha256": None, "queries": {str(k): v for k, v in proof.QUERIES.items()},
            "files": proof.seals(folder), "normalized_sha256": digest(packed(programs(folder)).encode()),
            "summary": summary, "gaps_without_sample": gaps}


def verify(folder=RELEASE):
    report = folder / "coverage.json"
    require(digest(report.read_bytes().replace(b"\r\n", b"\n")) == SEAL, "coverage version")
    expected = read_json(report)
    require(proof.seals(folder) == expected["files"], "field corruption")
    result = manifest(folder)
    require(result == expected, "changed counts or directory associations")
    return result["summary"]


def progress_rows():
    yield {"school_id": SCHOOL, "term": EDITION, "scenario_id": "illinois_catalog_projection",
           "run_id": VERSION, "evidence_type": "real_partial", "status": "reference_only",
           "coverage": read_json(RELEASE / "coverage.json")["summary"],
           "blocker": "published_examples_not_student_registration",
           "artifact_path": "university/catalogs/pathways/illinois/data/coverage.json"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--from-index", type=Path, help="lawfully held plain-text result inputs, never fetched here")
    parser.add_argument("--name")
    args = parser.parse_args()
    if args.name:
        for p in pages():
            if args.name.casefold() in p["title"].casefold():
                print(packed(p))
    elif args.out:
        if args.from_index:
            proof.save(args.out, proof.rebuild(args.from_index))
            write_json(args.out / "coverage.json", manifest(args.out))
        else:
            require(not args.out.exists(), "new file required")
            write_json(args.out, manifest())
    elif args.from_index:
        parser.error("--out required")
    else:
        print(packed(verify()))
