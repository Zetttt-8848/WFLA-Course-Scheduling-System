"""Incremental cumulative coverage. The parent release is read-only and independently verifiable."""
from __future__ import annotations

import argparse
from copy import deepcopy
from functools import lru_cache
from pathlib import Path

from ...model import packed, read_json, write_json
from ...verify import require
from ..emory import records as emory
from ..grainger import records as grainger
from ..union import coverage as baseline
from ..wharton import records as wharton
from ..wharton_sections import records as wharton_sections

prior = baseline.prior
SNAPSHOT = Path(__file__).with_name("coverage.json")
METRICS = baseline.METRICS
EVIDENCE, NAMED, SAMPLE, YEAR, FOUR = METRICS
GT, EMORY = baseline.GT, baseline.EMORY
VERSION = "program-reach-41-v2"
NEW = (grainger, wharton, wharton_sections, emory)
SOURCES = baseline.SOURCES + NEW


@lru_cache(maxsize=1)
def provenance():
    info = deepcopy(baseline.provenance())
    for module in NEW:
        for row in module.progress_rows():
            info[row["school_id"]]["supplements"].append(
                {"period": row["term"], "artifact": row["artifact_path"]})
    return info


def additions(school, support):
    observed = set()

    def add(name, pid, src):
        require(pid and src.startswith("https://"), "unresolved supplement")
        observed.update([EVIDENCE, name])
        support[EVIDENCE][pid].add(src)
        support[name][pid].add(src)

    if school == grainger.SCHOOL:
        # Current directory links only. Keep old curriculum maps separate.
        observed.update([SAMPLE, YEAR, FOUR])
        for row in grainger.load_paths():
            pid = row["program_id"]
            add(SAMPLE, pid, row["url"])
            years = {t["year"] for t in row["terms"] if any("code" in i for i in t["items"])}
            if years:
                add(YEAR, pid, row["url"])
            if years >= {1, 2, 3, 4}:
                add(FOUR, pid, row["url"])
        return ["grainger"], observed
    if school == wharton.SCHOOL:
        # School-wide single degree examples are not plan evidence for each concentration.
        data = wharton.load_paths()
        for row in data["concentrations"]:
            for link in row["links"]:
                add(EVIDENCE, link["program_id"], wharton.INDEX)
                add(EVIDENCE, link["program_id"], data["sources"][row["principal"]]["url"])
            for pid, ref in wharton.linked_lists(row):
                add(NAMED, pid, data["sources"][ref]["url"])
        return ["wharton"], observed
    if school == emory.SCHOOL:
        for p in emory.load_paths():
            if p["program_id"]:
                add(EVIDENCE, p["program_id"], p["url"])
                if emory.listed(p):
                    add(NAMED, p["program_id"], p["url"])
        return ["emory"], observed
    return [], observed


def school_rows(item):
    old, support = baseline.school_rows(item)
    extra, observed = additions(item.school, support)
    if not extra:
        return old, support
    counts = {}
    for metric in METRICS:
        require(support[metric].keys() <= item.programs.keys(), "insufficient directory evidence")
        checked = metric in observed or old["counts"][metric] is not None
        counts[metric] = len(support[metric]) if checked else None
        require((counts[metric] or 0) >= (old["counts"][metric] or 0), "coverage regression")
    require(support[FOUR].keys() <= support[YEAR].keys() <= support[SAMPLE].keys()
            <= support[EVIDENCE].keys() and support[NAMED].keys() <= support[EVIDENCE].keys(),
            "missing evidence links")
    counts["no_link_in_scope"] = len(item.programs) - len(support[EVIDENCE])
    counts["evidence_without_sample"] = len(support[EVIDENCE].keys() - support[SAMPLE].keys())
    return {**old, **provenance()[item.school], "layers": old["layers"] + extra, "counts": counts}, support


def build():
    parent = read_json(baseline.SNAPSHOT)
    schools = [school_rows(item)[0] for item in prior.reach.schools()]
    require(len(schools) == len({s["school_id"] for s in schools}) == 41, "school set")
    lookup = {s["school_id"]: s for s in parent["schools"]}
    for s in schools:
        before = lookup[s["school_id"]]
        require(all(s[k] == before[k] for k in ("primary", "expanded_unit", "directory_term")),
                "changed denominator")
    summary = {}
    for metric in METRICS:
        vals = [s["counts"][metric] for s in schools if s["counts"][metric] is not None]
        summary[metric] = {"checked_schools": len(vals), "positive_schools": sum(v > 0 for v in vals),
                           "program_ids": sum(vals)}
    directory = deepcopy(parent["directory"])
    for name in ("no_link_in_scope", "evidence_without_sample"):
        directory[name] = sum(s["counts"][name] for s in schools)
    require(summary[EVIDENCE]["program_ids"] + directory["no_link_in_scope"] == directory["primary"],
            "denominator balance")
    return {"schema": VERSION, "directory": directory, "summary": summary, "schools": schools}


def verify(deep=False):
    if deep:
        baseline.verify(True)
        for module in NEW:
            module.verify()
    actual = build()
    require(actual == read_json(SNAPSHOT), "coverage snapshot changed")
    return actual


def query(school, *, title=None, metric=EVIDENCE):
    """Preserve null for unmeasured metrics and [] for no matching IDs in a measured scope."""
    require(metric in METRICS, "unknown metric")
    selected = [item for item in prior.reach.schools() if item.school == school]
    require(len(selected) == 1, "unknown school")
    item, = selected
    row, support = school_rows(item)
    checked = row["counts"][metric] is not None
    for pid, p in item.programs.items():
        if title and title.casefold() not in p["name"].casefold():
            continue
        yield {"school_id": school, "program_id": pid, "name": p["name"], "degree": p["degree"],
               "directory": p["url"], "metric": metric, "layers": row["layers"],
               "sources": sorted(support[metric].get(pid, [])) if checked else None, **provenance()[school]}


def progress_rows():
    for s in read_json(SNAPSHOT)["schools"]:
        yield {"school_id": s["school_id"], "term": "mixed_editions",
               "scenario_id": "curriculum_evidence_by_program", "run_id": VERSION,
               "evidence_type": "real_partial", "status": "reference_only",
               "blocker": "limited_scope_no_individual_check",
               "coverage": {k: v for k, v in s.items() if k != "school_id"},
               "artifact_path": "university/catalogs/pathways/expanded/coverage.json"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--deep", action="store_true")
    parser.add_argument("--school")
    parser.add_argument("--title")
    parser.add_argument("--metric", choices=METRICS, default=EVIDENCE)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.school:
        for item in query(args.school, title=args.title, metric=args.metric):
            print(packed(item))
    elif args.out:
        require(not args.out.exists(), "new output required")
        write_json(args.out, build())
    else:
        data = verify(args.deep)
        print(packed({k: data[k] for k in ("directory", "summary")}))
