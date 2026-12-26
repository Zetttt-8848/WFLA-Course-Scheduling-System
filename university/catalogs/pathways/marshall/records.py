"""Marshall cohort-specific sample and admissions evidence with separate directory and pathway denominators."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from pathlib import Path
import re

from ...model import digest, packed, read_json, read_rows, write_json
from ...plans.collect import candidates
from ...verify import require
from ..westwood.proof import seal
from . import grid, rules, source
from .source import SCHOOL, TERM, REVIEW, VERSION

RELEASE = Path(__file__).parent / "data"
SEAL = "8bf8239e54825ed0649989b8495f1804cd5859f195fb52cd8c38a7c703c2ab10"
NOT_COURSE = {"note_area", "empty"}
ELIGIBLE = {"course", "one"}


def directory():
    items = candidates(SCHOOL)
    refs = {r["name"]: r for r in items}
    require(len(items) == len(refs) == 207, "directory mismatch")
    return refs


def load_paths(folder=RELEASE):
    refs = directory()
    sources = {row["ref"]: row for row in read_json(folder / "sources.json")["items"]}
    for row in read_rows(folder / "paths.jsonl"):
        meta = sources[row["ref"]]
        require(meta["cohort"] == row["scope"] and meta["tag"] == row["tag"], "index mismatch")
        prior = refs[source.TITLES[row["tag"]]]
        yield {**row, "id": f"marshall-{row['ref']}-{row['page']}", "school_id": SCHOOL, "program_id": prior["program_id"],
               "unit_ids": prior["unit_ids"], "name": prior["name"], "url": meta.get("download", meta["url"]),
               "status": "sample_only", "catalog_year": None,
               "issues": (["internship_term_conflict"] if row["tag"] == "BCA" else
                          ["mixed_campuses", "prior_index_current_filename_intake_review"] if row["tag"] == "WBB" else
                          ["archive_edition_unconfirmed"] if row["tag"] == "BAIR" else [])}


def credit_sum(items):
    actual = [s for s in items if s["kind"] not in NOT_COURSE]
    if not actual or not all(v["units"] for v in actual):
        return None
    return [sum(v["units"][i] for v in actual) for i in (0, 1)]


def term_options(year, season, *, program_id=None, cohort=None, folder=RELEASE):
    """Use the printed grade and semester. No conversion of the WBB relative terms to fall or spring."""
    for p in load_paths(folder):
        if program_id and p["program_id"] != program_id or cohort and p["scope"] != cohort:
            continue
        for t in p["terms"]:
            if (t["year"], t["season"]) == (year, season):
                yield {k: p[k] for k in ("id", "program_id", "name", "ref", "page", "scope", "issues",
                                         "url", "tag", "variant")} | {**t, "sum_including_optional": credit_sum(t["items"])}


def named_years(path):
    return {t["year"] for t in path["terms"] if any(v["kind"] in ELIGIBLE for v in t["items"])}


def support(folder=RELEASE):
    refs = directory()
    for p in load_paths(folder):
        years = named_years(p)
        url = p["url"] + (f"#page={p['page']}" if p["url"].endswith(".pdf") else "")
        for metric in ("evidence", "named_list", "sample", "sample_with_year_code"):
            yield metric, p["program_id"], url
        if years == {1, 2, 3, 4}:
            yield "sample_with_four_year_codes", p["program_id"], url
    for emphasis in rules.emphases():
        pid = refs[emphasis["name"]]["program_id"]
        yield "evidence", pid, emphasis["url"]
        if len(emphasis["gateway_any"]) >= 2 or emphasis["specific_menu"]:
            yield "named_list", pid, emphasis["url"]
    for key, url in ((rules.BUIN["name"], rules.BUIN["url"]), (source.TITLES["ACFN"], rules.ACFN["url"]),
                     (source.TITLES["BCA"], rules.BCA["url"]), (source.TITLES["BAIR"], rules.JOINT)):
        yield "evidence", refs[key]["program_id"], url
    yield "named_list", refs[source.TITLES["ACFN"]]["program_id"], rules.ACFN["url"]


def programs(folder=RELEASE):
    by_id = defaultdict(lambda: defaultdict(set))
    for metric, pid, url in support(folder):
        by_id[pid][metric].add(url)
    for row in directory().values():
        if row["program_id"] in by_id:
            yield {**row, "support": {k: sorted(v) for k, v in by_id[row["program_id"]].items()}}


def issues(folder=RELEASE):
    """Do not automatically resolve contradictions between advising sources."""
    for path in load_paths(folder):
        if path["tag"] != "BCA":
            continue
        match, = [(t, s) for t in path["terms"] for s in t["items"] if rules.BCA["internship"] in s["codes"]]
        term, slot = match
        require((term["year"], term["season"]) == (rules.BCA["year"], "fall"), "review potential change")
        yield {"id": path["id"], "course": rules.BCA["internship"], "pdf": path["url"],
               "column": term["column"], "slot": slot["slot"], "grid_semester": 1,
               "advising": rules.BCA, "resolution": None}


def _summary(paths):
    terms = [t for path in paths for t in path["terms"]]
    cells = [s for term in terms for s in term["items"]]
    codes = [s for s in cells if s["kind"] in ELIGIBLE]
    return {"samples": len(paths), "program_ids": len({p["program_id"] for p in paths}),
            "terms": len(terms), "positions": len(cells),
            "kinds": dict(Counter(s["kind"] for s in cells)), "flags": dict(Counter(v for s in cells for v in s["flags"])),
            "single_or_explicit_choice": len(codes), "unique_labels_in_singles_and_choices": len({c for s in codes for c in s["codes"]}),
            "unresolved_credit_positions": sum(v["units"] is None and v["kind"] not in NOT_COURSE for v in cells),
            "fully_numbered_years_samples": sum(named_years(p) == {1, 2, 3, 4} for p in paths),
            "fully_numbered_years_ids": len({p["program_id"] for p in paths if named_years(p) == {1, 2, 3, 4}})}


def manifest(folder=RELEASE):
    meta = read_json(folder / "sources.json")
    items = meta["items"]
    require([q["ref"] for q in items] == list(range(1, 19)) and
            [(q["at"], q["tag"]) for q in items[:17]] == list(enumerate(source.PROGRAMS, 59)),
            "source order")
    require([r["ref"] for r in items if r["type"] == "catalog_link_only"] == [12] and
            all(re.fullmatch("[a-f0-9]{64}", r["sha256"]) for r in items if r["ref"] != 12), "plan checksums")
    paths = list(load_paths(folder))
    require(len({p["id"] for p in paths}) == len(paths) and {p["ref"] for p in paths} ==
            set(range(1, 19)) - {12}, "source paths")
    for p in paths:
        years = {t["year"] for t in p["terms"]}
        require(len(p["terms"]) == 2*len(years) and years == set(range(5-len(years), 5)) and
                named_years(p), "grade coverage")
        for pos, t in enumerate(p["terms"], 1):
            require(t["column"] == pos and t["year"] == min(years) + (pos-1)//2, "year ordering")
            if p["tag"] != "WBB":
                require(t["season"] == ("fall" if pos % 2 else "spring") and t["campus"] == "USC", "semester mismatch")
            for j, slot in enumerate(t["items"], 1):
                require(slot["slot"] == j and (slot["units"] is None or 0 < slot["units"][0] <= slot["units"][1]),
                        "slot number or credits")
                if p["tag"] != "WBB":
                    require(all(grid.CODE.fullmatch(c) for c in slot["codes"]), "unsupported course syntax")
                require((slot["kind"] not in ELIGIBLE) or len(slot["codes"]) == 1 and slot["kind"] == "course" or
                        len(slot["codes"]) >= 2 and slot["kind"] == "one", "choice not preserved")
        if p["tag"] == "ACFN":
            for year, units in enumerate(p["year_totals"], 1):
                actual = credit_sum([v for t in p["terms"] if t["year"] == year for v in t["items"]])
                require(actual == [units, units], "ACFN printed annual total")
    metrics = Counter(k for p in programs(folder) for k in p["support"])
    finite = {key: len(list(rules.emphasis_examples(key))) for key in ("real-estate-finance", "risk-management")}
    finite["acfn"] = len(list(rules.acfn_examples()))
    summary = {"directory": len(directory()), "support": dict(metrics),
               "sample_index": 17, "index_pdfs": sum(r["type"] == "pdf" for r in items),
               "index_catalog_link_only": 1, "index_media": 1, "supplemental_archives": 1,
               "emphases": len(list(rules.emphases())), "local_option_counts": finite,
               "samples": _summary(paths), "by_scope": {s: _summary([p for p in paths if p["scope"] == s])
                                                       for s in sorted({p["scope"] for p in paths})},
               "bca_discrepancies": list(issues(folder))}
    return {"school_id": SCHOOL, "version": VERSION, "term": TERM, "reviewed": REVIEW,
            "status": "illustrative_multi_cohort_only", "policies": rules.public_rules(),
            "files": {s: seal(folder / s) for s in ("sources.json", "paths.jsonl")},
            "programs": digest(packed(list(programs(folder))).encode()), "summary": summary}


def verify(folder=RELEASE):
    path = folder / "coverage.json"
    require(seal(path) == SEAL, "coverage checksum")
    report = read_json(path)
    require(report == manifest(folder), "program or rule change")
    return report["summary"]


def progress_rows():
    yield {"school_id": SCHOOL, "term": TERM, "scenario_id": "usc_marshall_cohort_samples",
           "run_id": VERSION, "evidence_type": "real_partial", "status": "reference_only",
           "coverage": read_json(RELEASE / "coverage.json")["summary"],
           "blocker": "sample_cohort_differences_internship_term_and_cross_campus_ambiguity",
           "artifact_path": "university/catalogs/pathways/marshall/data/coverage.json"}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--from-directory", type=Path, default=RELEASE)
    cli.add_argument("--publish", action="store_true")
    cli.add_argument("--program")
    args = cli.parse_args()
    if args.publish:
        out = args.from_directory / "coverage.json"
        require(not out.exists(), "use a new release")
        write_json(out, manifest(args.from_directory))
        print(seal(out))
    elif args.program:
        for row in load_paths(args.from_directory):
            if row["tag"] == args.program:
                print(packed(row))
    else:
        print(packed(verify(args.from_directory)))
