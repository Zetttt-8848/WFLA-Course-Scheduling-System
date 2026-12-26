"""Penn undergraduate pathways. Course-unit-only calendars and retrospective counts are separate."""
from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

from . import parse, proof, supplement as extra
from .parse import ACCESSED, SCHOOL, VERSION
from ...model import digest, packed, read_json, write_json
from ...verify import require

RELEASE = Path(__file__).with_name("data")
SEAL = "0b2c7ba998ef435f8eaa5031e61ca32c190af92017451037e15fdfe9df3aed3d"
DMD = parse.ROOT + "digital-media-design-bse/"
VIC = parse.ROOT + "visual-interactive-computing-bse/"
POLICY_VALUES = {
    "capstone_fall_2027": {"effective_offering": "Fall 2027", "target": "senior_capstone",
                          "prior_groups": ["all_business_fundamentals", "leadership_journey", "other_prerequisites"]},
    "dmd_last_2026": {"last_admission": "Fall 2026"},
    "vic_start_2027": {"target": VIC, "first_admission": "Fall 2027", "supersedes": DMD},
    "restricted_statistics_2021": {"effective": "Fall 2021", "only_free_electives": ["STAT 4050", "STAT 4220"]},
    "engineering_2020": {"specific_program_entry": "Fall 2020 onward"},
}


def pages(folder=RELEASE):
    """Emit the selected official program pages, including paused or incomplete entries."""
    by_url = {p["url"]: p for p in proof.directory().values() if p["url"].startswith(parse.ROOT)}
    seen = set()
    for v in proof.load(folder):
        url = v["url"]
        require(url not in seen and url in by_url, "page identity")
        seen.add(url)
        ref = by_url[url]
        rules_source = v["rules_source"] or v
        require(proof.valid(v, ref) and proof.valid(rules_source, ref), "program and title")
        main = parse.parse_hit(v)
        second = main if rules_source is v else parse.parse_hit(rules_source)
        codes = sorted({c for r in second["rules"] for c in r["codes"]})
        policies = []
        for source, profile, line, key in v["policy_locators"]:
            require(source.removesuffix("index.html") == url and profile in proof.QUERIES
                    and type(line) is int and line > 0 and key in POLICY_VALUES, "policy scope")
            policies.append({"url": source, "profile": profile, "line": line, "key": key, **POLICY_VALUES[key]})
        # These statements govern admission, not the calendar of a particular student.
        if url == VIC:
            policies.append({"url": DMD, "locator": "admission note", "key": "vic_start_2027",
                             **POLICY_VALUES["vic_start_2027"]})
        yield {"school_id": SCHOOL, "program_id": ref["program_id"], "unit_ids": ref["unit_ids"],
               "name": ref["name"], "degree": ref["degree"], "url": v["source"], "profile": v["profile"],
               "cohort": v["cohort"], "accessed": ACCESSED,
               "rules_url": rules_source["source"], "rules_profile": rules_source["profile"],
               "rules_cohort": rules_source["cohort"], "rules": second["rules"], "labels": codes,
               "subtotals": second["subtotals"], "status": main["status"], "policies": policies,
               "plans": main["plans"], "temporal_review": v["cohort"] is None or url in {DMD, VIC}
               or any(x["key"] == "engineering_2020" for x in policies)}


def programs(folder=RELEASE):
    """One record for every primary ID. No teaching history or applicant data."""
    data = {k: {"school_id": SCHOOL, "program_id": k, "unit_ids": v["unit_ids"], "degree": v["degree"],
                "directory": v["url"], "source": None, "named_source": None, "scope": "unresolved"}
            for k, v in proof.directory().items()}
    for v in pages(folder):
        pid = v["program_id"]
        data[pid].update(source=v["url"], scope="catalog", term=v["cohort"], status=v["status"],
                         named_source=v["rules_url"] if len(v["labels"]) >= 2 else None)
    for v in extra.communication():
        data[v["program_id"]].update(scope="communication", source=v["url"], term=v["term"],
                                     named_source=v["url"], rule_url=extra.CONCENTRATIONS)
    for v in extra.interdisciplinary():
        pid = v["program_id"]
        require(v["url"] == data[pid]["directory"] and not data[pid]["source"], "combined program identity")
        data[pid].update(scope="interdisciplinary", source=v["url"], term=v["term"], section=v["section"])
    data[extra.NHCM_ID]["named_source"] = extra.NHCM_URL
    data[extra.ARABIC["program_id"]].update(scope="partial_language_rule", source=extra.ARABIC["url"],
                                              term=extra.ARABIC["term"], named_source=extra.ARABIC["url"])
    return list(data.values())


def _grids(folder):
    for v in pages(folder):
        meta = {k: v[k] for k in ("school_id", "program_id", "unit_ids", "url", "name", "cohort", "accessed",
                                   "profile", "policies", "temporal_review")}
        for i, plan in enumerate(v["plans"], 1):
            yield {**meta, "id": v["url"] + "#grid-" + str(i), **plan}


def load_templates(folder=RELEASE):
    """Fall/Spring totals or unnumbered Fall/Spring/Summer BAAS loads without specific course positions."""
    for p in _grids(folder):
        if p["kind"] == "load_only":
            yield p


def load_paths(folder=RELEASE):
    """School-authored samples only. Retrospective evidence never enters the course/term API."""
    for p in _grids(folder):
        if p["kind"] in {"coded", "categories"}:
            yield p
    ref = proof.directory()[extra.NHCM_ID]
    yield {"school_id": SCHOOL, "accessed": ACCESSED, "profile": "manual",
           "unit_ids": ref["unit_ids"], "name": "NHCM", **extra.nhcm()}


def term_options(year, season, *, program_id=None, exact_cu=False, folder=RELEASE):
    """Individual template terms for study planning, never a forecast of registrations."""
    require(type(year) is int and 1 <= year <= 6 and season in {"fall", "spring", "summer"}, "term")
    if program_id is not None:
        require(program_id in proof.directory(), "program ID")
    for path in load_paths(folder):
        if program_id is not None and program_id != path["program_id"]:
            continue
        if exact_cu and not path["verified_cu"]:
            continue
        options = [t for t in path["terms"] if t["year"] == year and t["season"] == season]
        if len(options) == 1:
            yield {k: path[k] for k in ("program_id", "id", "name", "url", "cohort", "profile",
                                         "temporal_review", "verified_cu")} | options[0]


def support(folder=RELEASE):
    """Counts use the same ID basis as reach7. Do not inflate samples with workload-only charts."""
    for ref in programs(folder):
        if ref["source"]:
            yield "evidence", ref["program_id"], ref["source"]
        if ref["named_source"]:
            yield "named_list", ref["program_id"], ref["named_source"]
    for p in load_paths(folder):
        yield "sample", p["program_id"], p["url"]
        if p["years_with_codes"]:
            yield "sample_with_year_code", p["program_id"], p["url"]
        if {1, 2, 3, 4} <= set(p["years_with_codes"]):
            yield "sample_with_four_year_codes", p["program_id"], p["url"]
    for field, metric in (("templates", "sample"), ("templates_with_year_code", "sample_with_year_code"),
                          ("templates_with_first_four", "sample_with_four_year_codes")):
        if extra.VIPER[field]:
            yield metric, extra.VIPER_ID, extra.VIPER["url"]


def manifest(folder=RELEASE):
    members = programs(folder)
    metrics = {}
    for metric, pid, url in support(folder):
        require(url.startswith("https://"), "source protocol")
        metrics.setdefault(metric, set()).add(pid)
    require(metrics["sample_with_four_year_codes"] <= metrics["sample_with_year_code"] <= metrics["sample"]
            <= metrics["evidence"] and metrics["named_list"] <= metrics["evidence"], "coverage hierarchy")
    src = list(pages(folder))
    templates = list(load_templates(folder))
    require(not metrics["sample"].intersection(p["program_id"] for p in templates), "aggregate leakage")
    authored = list(load_paths(folder))
    terms = [t for p in authored for t in p["terms"]]
    items = [r for t in terms for r in t["items"]]
    ct = list(extra.communication())
    supplementary = {
        "interdisciplinary": list(extra.interdisciplinary()), "communication": extra.COMM_RULE,
        "arabic": extra.ARABIC, "historical_unlinked": extra.HISTORICAL, "viper_page_counts": extra.VIPER,
        "nhcm": extra.nhcm(), "policy_definitions": POLICY_VALUES,
    }
    summary = {
        "primary": len(members), "scope": dict(Counter(p["scope"] for p in members)),
        "catalog_page_years": dict(Counter(v["cohort"] or "undated" for v in src)),
        "policies_by_page": dict(Counter(p["key"] for v in src for p in v["policies"])),
        "ids": {k: len(s) for k, s in metrics.items()},
        "rules_rows": sum(len(v["rules"]) for v in src), "rules_codes": len({c for v in src for c in v["labels"]}),
        "authored_samples": len(authored), "authored_terms": len(terms),
        "authored_1_to_4_ordered_eight": sum(p["ordered_eight"] for p in authored),
        "authored_with_first_four": sum({1, 2, 3, 4} <= set(p["years_with_codes"]) for p in authored),
        "authored_cu_checked": sum(p["verified_cu"] for p in authored),
        "authored_term_balance": dict(Counter(t["balance"] for t in terms)),
        "authored_rows": len(items), "authored_coded_rows": sum(bool(r["codes"]) for r in items),
        "authored_codes": len({c for r in items for c in r["codes"]}),
        "authored_bundle_types": dict(Counter(b["mode"] for t in terms for b in t.get("bundles", []))),
        "retrospective_only": dict(extra.VIPER),
        "load_only_ids": len({p["program_id"] for p in templates}),
        "load_only_templates": len(templates), "load_only_terms": sum(len(p["terms"]) for p in templates),
        "load_only_eight": sum(p["ordered_eight"] for p in templates),
        "load_only_verified_cu": sum(p["verified_cu"] for p in templates),
        "communication_entries": sum(len(d["published_terms"]) for d in ct),
        "communication_codes": len({k for d in ct for k in d["published_terms"]}),
        "communication_advertised": dict(Counter(t for d in ct for ts in d["published_terms"].values() for t in ts)),
        "communication_standard_three_course_subsets": {
            d["program_id"]: sum(1 for _ in extra.communication_options(d["program_id"])) for d in ct},
    }
    return {"school_id": SCHOOL, "version": VERSION, "accessed": ACCESSED,
            "evidence": "public_catalog_index_and_official_supplements", "status": "real_partial_reference_only",
            "originals_sha256": None, "queries": {str(k): v for k, v in proof.QUERIES.items()},
            "files": proof.seals(folder) | {"communication.json": digest(
                extra.COMM_FILE.read_bytes().replace(b"\r\n", b"\n"))},
            "evidence_sha256": digest(packed([members, src, supplementary, ct]).encode()),
            "summary": summary, "supplement": supplementary,
            "unmatched": [r for r in members if not r["source"]],
            "needs_cu_review": [p["url"] for p in authored if not p["verified_cu"]]}


def verify(folder=RELEASE):
    path = folder / "coverage.json"
    require(digest(path.read_bytes().replace(b"\r\n", b"\n")) == SEAL, "manifest checksum")
    expected = read_json(path)
    require(proof.seals(folder).items() <= expected["files"].items(), "source projection checksum")
    report = manifest(folder)
    require(report == expected, "changed fields, scope or metrics")
    return report["summary"]


def progress_rows():
    yield {"school_id": SCHOOL, "term": "mixed_editions", "scenario_id": "penn_program_evidence",
           "run_id": VERSION, "evidence_type": "real_partial", "status": "reference_only",
           "coverage": read_json(RELEASE / "coverage.json")["summary"],
           "blocker": "course_units_only_and_example_scope",
           "artifact_path": "university/catalogs/pathways/penn/data/coverage.json"}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--from-index", type=Path)
    cli.add_argument("--out", type=Path)
    cli.add_argument("--name")
    args = cli.parse_args()
    if args.from_index:
        if not args.out:
            cli.error("--out required")
        proof.save(args.out, proof.rebuild(args.from_index))
        write_json(args.out / "coverage.json", manifest(args.out))
    elif args.out:
        require(not args.out.exists(), "choose a new path")
        write_json(args.out, manifest())
    elif args.name:
        for r in pages():
            if args.name.casefold() in r["name"].casefold():
                print(packed(r))
    else:
        print(packed(verify()))
