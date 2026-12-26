"""Counterfactual term-pair screening on selected public UVA timetables."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import date
from pathlib import Path

from ...model import digest, packed, read_json, read_rows, write_json, write_rows
from ...verify import require
from ..uva_chemical import records as chemical
from ..uva_register import records as register
from ..westwood.proof import seal
from . import packing, sequences, source


RELEASE = Path(__file__).parent / "data"
VERSION = "uva-pairs-v1"
SEAL = "074d02ff59b6ad0c40605056187ac649c80d246d87699e085f611f1e3deb24a8"


def rules(folder=RELEASE):
    return read_json(folder / "rules.json")


def paths(folder=RELEASE):
    """Distinct partial models. These are not program inventory or new official sample sequences."""
    yield from read_rows(folder / "paths.jsonl")


def trials(folder=RELEASE):
    yield from read_rows(folder / "trials.jsonl")


def comparisons(folder=RELEASE):
    return read_json(folder / "comparisons.json")


def compute(rule_data, roster):
    models = list(sequences.paths(rule_data))
    checks = sequences.concordance(rule_data, roster)
    checks["intro_cs"] = sequences.role_coverage(rule_data, roster)
    reports = {}
    cross = []
    touched = set()

    def scenario_id(spec):
        key = digest(packed(spec).encode())[:16]
        if key not in reports:
            calculated = packing.solve(roster, spec)
            packing.replay(roster, calculated)
            reports[key] = {"id": key, **calculated}
            touched.update((r["term"], r["class_id"]) for cell in packing.domains(roster, spec) for r in cell)
        require(reports[key]["spec"] == spec, "scenario hash collision")
        return key

    for model in models:
        model["rule_evidence"] = sequences.timing(model, rule_data)
        has_pairing = any(set(courses) & packing.PAIRED for courses in model["terms"].values())
        for association in (["first_digit", "any"] if has_pairing else ["not_applicable"]):
            for gap in (0, 10, 11, 15):
                a, b = (scenario_id(sequences.scenario(model, term, gap, association))
                        for term in sequences.TERMS)
                left, right = reports[a], reports[b]
                # Distinct seasons use disjoint class identifiers, with no individual references or carry-over seats.
                lower, upper = (min(left[x], right[x]) for x in ("packed", "upper"))
                cross.append({"path": model["id"], "break_minutes": gap, "paired_components": association,
                              "fall": a, "spring": b, "lower": lower, "upper": upper, "closed_bound": lower == upper,
                              "combinations_if_cartesian": left["clock_and_pairing_tuples"]*
                              right["clock_and_pairing_tuples"]})
    checks["conditional_pairs"] = cross
    senior, = (p for p in models if p["id"] == "chemical_y4_core")
    removals = []
    labs = [r["class_id"] for r in roster if r["term"] == sequences.TERMS[0] and
            (r["course"], r["component"]) == ("CHE 4491", "Laboratory")]
    for cid in labs:
        for gap in (10, 11):
            spec = sequences.scenario(senior, sequences.TERMS[0], gap, "not_applicable")
            removals.append({"removed": cid, "gap": gap, "trial": scenario_id({**spec, "removed": [cid]})})
    checks["senior_lab_removals"] = removals
    checks["distinct_class_keys_in_domains"] = len(touched)
    return models, list(reports.values()), checks


def manifest(folder):
    docs = read_json(folder / "sources.json")
    require({k: x["url"] for k, x in docs["pages"].items()} == source.URLS, "authority set")
    roster = list(register.sections())
    evidence = rules(folder)
    models, results, checks = compute(evidence, roster)
    require(models == list(paths(folder)), "model drift")
    require(results == list(trials(folder)), "tuple or seat certificate drift")
    require(checks == comparisons(folder), "cross-term comparison drift")
    pair_rows = checks["conditional_pairs"]
    summary = {
        "sources": len(docs["pages"]), "course_rules": len(evidence["catalog"]),
        "catalog_vs_department_group_differences": len(checks["catalog_differences_vs_department"]),
        "paths": len(models), "years": dict(Counter(str(p["year"]) for p in models)),
        "distinct_class_keys_in_domains": checks["distinct_class_keys_in_domains"],
        "distinct_term_trials": len(results), "term_bounds_closed": sum(r["closed_bound"] for r in results),
        "conditional_pairs": len(pair_rows), "pair_bounds_closed": sum(r["closed_bound"] for r in pair_rows),
        "senior_lab_removals": len(checks["senior_lab_removals"]),
        "named_levels": {p["id"]: [[r["break_minutes"], r["lower"], r["upper"]] for r in pair_rows
                                    if r["path"] == p["id"] and r["paired_components"] != "any"]
                         for p in models},
    }
    files = ["sources.json", "paths.jsonl", "rules.json", "trials.jsonl", "comparisons.json"]
    return {"version": VERSION, "school_id": register.SCHOOL, "terms": sequences.TERMS, "reviewed": docs["reviewed"],
            "summary": summary, "dependencies": {
                "course_timetable": seal(register.RELEASE / "coverage.json"),
                "chemical_templates": seal(chemical.RELEASE / "coverage.json")},
            "files": {n: seal(folder / n) for n in files}}


def publish(raw, folder, reviewed):
    date.fromisoformat(reviewed)
    require(not folder.exists(), "new release directory required")
    register.verify()
    chemical.verify()
    pages, rule_data = source.extract(raw)
    models, results, checks = compute(rule_data, list(register.sections()))
    folder.mkdir(parents=True, exist_ok=False)
    write_json(folder / "sources.json", {"reviewed": reviewed, "pages": pages})
    write_json(folder / "rules.json", rule_data)
    write_rows(folder / "paths.jsonl", models)
    write_rows(folder / "trials.jsonl", results)
    write_json(folder / "comparisons.json", checks)
    write_json(folder / "coverage.json", manifest(folder))
    return seal(folder / "coverage.json")


def verify(folder=RELEASE):
    register.verify()
    chemical.verify()
    path = folder / "coverage.json"
    require(seal(path) == SEAL, "release checksum")
    report = read_json(path)
    require(report == manifest(folder), "logic or input drift")
    return report["summary"]


def progress_rows():
    yield {"school_id": register.SCHOOL, "term": "fall_2026_and_spring_2027",
           "scenario_id": "uva_engineering_term_pair_counterfactuals", "run_id": VERSION,
           "evidence_type": "real_partial", "status": "reference_only",
           "coverage": read_json(RELEASE / "coverage.json")["summary"],
           "blocker": "conditional_component_links_prior_credit_and_synthetic_capacity_only",
           "artifact_path": "university/catalogs/pathways/uva_pairs/data/coverage.json"}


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
