"""UVA Education and Human Development undergraduate program evidence, v1."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import date
from pathlib import Path

from ...model import digest, packed, read_json, read_rows, write_json, write_rows
from ...plans.collect import candidates
from ...verify import require
from ..westwood.proof import seal
from . import source, conditions, branches

SCHOOL = "virginia.edu"
VERSION = "uva-education-v1"
RELEASE = Path(__file__).parent / "data"
SEAL = "a835338e8150864e5ff5cbcb48c7865daae14ecd7096b16604a9e305479c9ee7"
METRICS = ("evidence", "named_list", "sample", "sample_with_year_code", "sample_with_four_year_codes")


def directory():
    rows = {p["name"]: p for p in candidates(SCHOOL) if "B.S.Ed." in p["name"]}
    require(set(rows) == {n+", B.S.Ed." for n in source.NAMES.values()}, "directory titles")
    return {k: rows[n+", B.S.Ed."] for k, n in source.NAMES.items()}


def sources(folder=RELEASE):
    return read_json(folder / "sources.json")["items"]


def programs(folder=RELEASE):
    """A common admissions recommendation alone does not qualify as a named major course list."""
    lookup = directory()
    for page in sources(folder):
        key = page["key"]
        if key not in lookup:
            continue
        p = lookup[key]
        yield {**p, **page, "directory_url": p["url"], "teaching": key in source.TEACHING,
               "relative_transfer_guide": key == "speech"}


def load_paths(folder=RELEASE):
    """Unexpanded teacher templates. Use teaching_options before treating a term as a bundle."""
    refs = directory()
    for path in read_rows(folder / "plans.jsonl"):
        p = refs[path["key"]]
        yield {"id": "uva-ed-"+path["key"], "school_id": SCHOOL, "program_id": p["program_id"],
               "name": p["name"], "unit_ids": p["unit_ids"], "url": source.URLS[path["key"]],
               "catalogue_year": None, "status": "published_upper_year_template", **path}


def rules(folder=RELEASE):
    return read_json(folder / "conditions.json")


def speech_transfer(folder=RELEASE):
    p = directory()["speech"]
    return {"id": "uva-ed-transfer", "school_id": SCHOOL, "program_id": p["program_id"],
            "name": p["name"], "unit_ids": p["unit_ids"], "url": source.URLS["transfer"],
            "status": "partial_transfer_template", **rules(folder)["transfer"]}


def teaching_options(key, *, entry_year=3, still_due=branches.CONDITIONAL, folder=RELEASE):
    require(key in source.TEACHING, "review program")
    p = next(path for path in load_paths(folder) if path["key"] == key)
    for i, branch in enumerate(branches.teaching_options(p, entry_year=entry_year, still_due=still_due), 1):
        yield {**p, **branch, "variant": i, "scope": "named_options_only"}


def support(folder=RELEASE):
    for p in programs(folder):
        yield "evidence", p["program_id"], p["url"]
        if p["key"] != "kinesiology":
            yield "named_list", p["program_id"], (source.URLS["transfer"] if p["relative_transfer_guide"] else p["url"])
        if p["teaching"]:
            yield "sample", p["program_id"], p["url"]
            yield "sample_with_year_code", p["program_id"], p["url"]
    guide = speech_transfer(folder)
    yield "sample", guide["program_id"], guide["url"]


def manifest(folder):
    docs = read_json(folder / "sources.json")
    linked = list(programs(folder))
    require({d["key"]: d["url"] for d in docs["items"]} == source.URLS, "source list")
    require(len({p["program_id"] for p in linked}) == len(linked) == 8, "degree links")
    require(all(p["degree_units"] == 120 for p in linked), "degree units")
    plans = list(load_paths(folder))
    require([p["key"] for p in plans] == list(source.TEACHING), "teaching titles")
    stats = []
    for p in plans:
        terms = p["terms"]
        require([(t["year"], t["season"]) for t in terms] ==
                [(3, "fall"), (3, "spring"), (4, "fall"), (4, "spring")], "term labels")
        slots = [s for t in terms for s in t["items"]]
        require(len({s["slot"] for s in slots}) == len(slots), "slot locators")
        options = list(branches.teaching_options(p))
        for option in options:
            items = [s for t in option["terms"] for s in t["items"]]
            require(len(items) == 16 and all(s["selected"] in s["codes"] for s in items), "selection")
            require([s["units"] for s in items if any(a.startswith("internship_") for a in s["flags"])]
                    == [[6, 6], [12, 12]], "internship amounts")
            require(all(s["track"] in (None, option["field"]) for s in items), "mixed teaching field")
        stats.append({"program_id": p["program_id"], "key": p["key"],
                      "slots_before_selection": len(slots), "explicit_units": sum(bool(s["units"]) for s in slots),
                      "variants_both_due": len(options),
                      "variants_neither_due": len(list(branches.teaching_options(p, still_due=()))),
                      "fall_site_days": p["conditions"]["fall_site"]["days_per_week"]})
    guide = speech_transfer(folder)
    policy = rules(folder)
    variants = list(branches.speech_core_variants(guide))
    require(sum(i["units"] for i in guide["core"]) == policy["speech"]["major_units"]["core"], "transfer core")
    require(len(guide["core"]) == 7 and len(variants) == 4, "speech path options")
    require(sum(policy["speech"]["distribution"].values()) == 36, "distribution sum")
    hits = Counter(key for key, _, _ in support(folder))
    totals = {k: sum(s[k] for s in stats) for k in
              ("slots_before_selection", "explicit_units", "variants_both_due", "variants_neither_due")}
    return {"version": VERSION, "reviewed": docs["reviewed"], "school_id": SCHOOL,
            "summary": {"linked_programs": len(linked), "sources": len(docs["items"]),
                        "teaching_templates": len(plans), "teaching_terms": sum(len(p["terms"]) for p in plans),
                        **totals, "transfer_relative_templates": 1, "transfer_core_variants": len(variants),
                        "by_metric": {m: hits[m] for m in METRICS}},
            "teaching": stats, "directory_sha256": digest(packed(directory()).encode()),
            "files": {n: seal(folder / n) for n in ("sources.json", "conditions.json", "plans.jsonl")}}


def publish(raw, folder, reviewed):
    date.fromisoformat(reviewed)
    require(not folder.exists(), "fresh folder required")
    pages = source.read_index(raw)
    plans, guide = source.extract(raw)
    details = {**conditions.data(pages), "transfer": guide}
    docs = []
    for key, url in source.URLS.items():
        document = {"key": key, "url": url, "source_sha256": None,
                    "reason": "public_index_no_original_bytes", "catalogue_year": None,
                    "reviewed": reviewed, "line_range": [min(pages[key]), max(pages[key])]}
        if key == "transfer":
            document.update(catalogue_year="2026-27", locator="Transfer Guide pp.1-3",
                            page_first_lines=[0, 81, 135])
        elif key == "admission":
            document.update(locator="General Education Requirements")
        else:
            document.update(degree_units=120, credit_line=source.CREDIT_LINES[key],
                            locator=source.NAMES[key]+", B.S.Ed.")
        docs.append(document)
    folder.mkdir(parents=True, exist_ok=False)
    write_json(folder / "sources.json", {"reviewed": reviewed, "items": docs})
    write_rows(folder / "plans.jsonl", plans)
    write_json(folder / "conditions.json", details)
    write_json(folder / "coverage.json", manifest(folder))
    return seal(folder / "coverage.json")


def verify(folder=RELEASE):
    path = folder / "coverage.json"
    require(seal(path) == SEAL, "release checksum")
    report = read_json(path)
    require(report == manifest(folder), "directory, curriculum or source change")
    return report["summary"]


def progress_rows():
    yield {"school_id": SCHOOL, "term": "undated_and_2026_27_transfer", "scenario_id": "uva_education",
           "run_id": VERSION, "evidence_type": "real_partial", "status": "reference_only",
           "coverage": read_json(RELEASE / "coverage.json")["summary"],
           "blocker": "unobserved_offerings_site_hours_eligibility_and_remaining_courses",
           "artifact_path": "university/catalogs/pathways/uva_education/data/coverage.json"}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--raw", type=Path)
    cli.add_argument("--out", type=Path)
    cli.add_argument("--reviewed")
    args = cli.parse_args()
    if args.raw or args.out or args.reviewed:
        require(all((args.raw, args.out, args.reviewed)), "require --raw --out --reviewed")
        print(publish(args.raw, args.out, args.reviewed))
    else:
        print(packed(verify()))
