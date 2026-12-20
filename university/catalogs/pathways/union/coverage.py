"""Reach of published program evidence. Use program IDs as the deduplication unit."""
from __future__ import annotations

import argparse
from functools import lru_cache
from pathlib import Path

from ...model import BASE, packed, read_json, read_rows, write_json
from ...verify import require
from ..combined import coverage as prior
from ..departments import records as departments
from ..engineering import records as engineering
from ..georgetown import records as georgetown
from ..chicago import records as chicago
from ..michigan import records as michigan
from ..transitions import records as transitions
from ..viterbi import records as viterbi

SNAPSHOT = Path(__file__).with_name("coverage.json")
METRICS = prior.METRICS
# Include named course tables and lists, not just a few prerequisite examples.
EVIDENCE, NAMED, SAMPLE, YEAR, FOUR = METRICS
VERSION = "program-reach-41-v1"
SOURCES = (engineering, transitions, chicago, georgetown, departments, michigan, viterbi)
GT = "gatech.edu"
EMORY = "emory.edu"


@lru_cache(maxsize=1)
def provenance():
    """The directory vintage is not necessarily the program evidence vintage."""
    base = read_json(prior.reach.HERE / "coverage.json")["institutions"]
    extra = {"bc.edu": "boston/data", "bu.edu": "data/bu.edu", "berkeley.edu": "discovery/data",
             "ucla.edu": "samueli/data", "stanford.edu": "stanford/data"}
    records = {}
    for item in base:
        school = item["school_id"]
        paths = item["inputs"] + (["pathways/" + extra[school]] if school in extra else [])
        require(all((BASE / rel).exists() for rel in paths), "missing evidence layer")
        records[school] = {"directory_term": item["directory_term"], "prior_sources": paths,
                           "supplements": []}
    for module in SOURCES:
        for row in module.progress_rows():
            records[row["school_id"]]["supplements"].append(
                {"period": row["term"], "artifact": row["artifact_path"]})
    return records


def extension(school, support):
    """Return checked metrics separately. A missing source type is not counted as zero."""
    checked = set()

    def add(key, pid, url):
        require(pid and url.startswith(("https://", "http://")), "missing source")
        checked.add(key)
        support[key][pid].add(url)
        if key != EVIDENCE:
            add(EVIDENCE, pid, url)

    def sample(pid, url, years):
        checked.update([YEAR, FOUR])
        add(SAMPLE, pid, url)
        if years - {None}:
            add(YEAR, pid, url)
        if years >= {1, 2, 3, 4}:
            add(FOUR, pid, url)

    if school in engineering.SOURCES:
        for p in read_rows(engineering.RELEASE / (school + ".jsonl")):
            pid = p["program_id"]
            if not pid:
                continue
            if school == engineering.TUFTS:
                add(EVIDENCE, pid, engineering.PAGES["tufts"])
            elif school == engineering.CORNELL:
                require(p["year"] is None, "new Cornell labels")
                sample(pid, p["url"], set())
            else:
                plan = p["roadmap"]
                years = {t["year"] for t in plan["periods"] if any(s[2] for s in t["slots"])}
                sample(pid, plan["url"], years)
                if any(r[1] for r in p["requisites"]["rules"]):
                    add(NAMED, pid, p["requisites"]["url"])
        return "engineering", checked
    if school in (GT, EMORY):
        data = read_json(transitions.RELEASE)
        if school == GT:
            for row in data["participation"]:
                add(EVIDENCE, row["program_id"], data["sources"]["coop"]["url"])
            for dest in data["programs"]["destinations"].values():
                add(EVIDENCE, dest["program_id"], data["sources"]["matrix"]["url"])
        else:
            pid = data["programs"]["partner"]["route_entry"]
            for source in ["index", "manual"]:
                add(EVIDENCE, pid, data["sources"][source]["url"])
        return "transitions", checked
    if school == chicago.SCHOOL:
        data = read_json(chicago.RELEASE / "coverage.json")
        for key in ("degrees", "revision", "faq"):
            add(EVIDENCE, data["program_id"], data["sources"][key]["url"])
        if any(item["code"] for item in read_rows(chicago.RELEASE / "areas.jsonl")):
            add(NAMED, data["program_id"], data["sources"]["areas"]["url"])
        return "chicago", checked
    if school == georgetown.SCHOOL:
        bank = {t["id"]: t for t in read_rows(georgetown.RELEASE / "tables.jsonl")}
        for p in read_rows(georgetown.RELEASE / "pages.jsonl"):
            pid = p["program_id"]
            if not pid:
                continue
            add(EVIDENCE, pid, p["url"])
            if any(row[3] for key in p["tables"] for row in bank[key]["rows"]):
                add(NAMED, pid, p["url"])
            for table in p["plans"]:
                sample(pid, p["url"], {prior.reach.year_number(t["year"]) for t in table["periods"]
                                        if any(c[4] for c in t["cells"])})
        return "georgetown", checked
    if school in departments.URL:
        data = departments.load_profiles()[school]
        for p in data["programs"]:
            pid = p["program_id"]
            for key in data["rules"]["sources"]:
                add(EVIDENCE, pid, data["sources"][key]["url"])
            for plan in data.get("samples", []):
                sample(pid, data["sources"]["samples"]["url"],
                       {row["year"] for row in plan["rows"] if row["one_of"]})
        return "departments", checked
    if school == michigan.SCHOOL:
        data = michigan.load_paths()
        for example in data["examples"]:
            sample(data["program_id"], data["sources"]["paths"]["url"],
                   {t["year"] for t in example["terms"] if any("code" in i for i in t["items"])})
        add(EVIDENCE, data["program_id"], data["sources"]["annual"]["url"])
        return "michigan", checked
    if school == viterbi.SCHOOL:
        for p in viterbi.load_paths():
            sample(p["program_id"], viterbi.PDF,
                   {t["year"] for t in p["terms"] if any(i["codes"] for i in t["items"])})
        return "viterbi", checked
    return None, checked


def school_rows(item):
    prior_row, support = prior.rows(item)
    previous = {metric for metric in METRICS if prior_row["counts"][metric] is not None}
    layer, visited = extension(item.school, support)
    observed = previous | visited
    for metric in METRICS:
        require(support[metric].keys() <= item.programs.keys(), "unknown program")
        require(not support[metric] or metric in observed, "missing metric status")
    require(support[FOUR].keys() <= support[YEAR].keys() <= support[SAMPLE].keys()
            <= support[EVIDENCE].keys(), "sample containment")
    require(support[NAMED].keys() <= support[EVIDENCE].keys(), "named list containment")
    counts = {k: len(support[k]) if k in observed else None for k in METRICS}
    counts["no_link_in_scope"] = len(item.programs) - len(support[EVIDENCE])
    counts["evidence_without_sample"] = len(support[EVIDENCE].keys() - support[SAMPLE].keys())
    sources = [k for k in (prior_row["source_layer"], layer) if k]
    row = {k: v for k, v in prior_row.items() if k not in ("source_layer", "counts")}
    return {**row, "layers": sources, "counts": counts, **provenance()[item.school]}, support


def build():
    schools = [school_rows(item)[0] for item in prior.reach.schools()]
    require(len(schools) == 41 and len({s["school_id"] for s in schools}) == len(schools), "school keys")
    summary = {}
    for metric in METRICS:
        counts = [s["counts"][metric] for s in schools if s["counts"][metric] is not None]
        summary[metric] = {"checked_schools": len(counts), "positive_schools": sum(n > 0 for n in counts),
                           "program_ids": sum(counts)}
    cohort = {k: sum(s[k] for s in schools) for k in ("primary", "expanded_unit")}
    for key in ("no_link_in_scope", "evidence_without_sample"):
        cohort[key] = sum(s["counts"][key] for s in schools)
    geo = georgetown.verify()
    cohort["mixing_caveats"] = {
        "emory_route_not_independent_major": 1,
        "georgetown_ids_with_only_flagged_pages": geo["linked_directory_ids"] - geo["linked_clear_ids"],
        "tufts_index_only": next(s["counts"][EVIDENCE] for s in schools if s["school_id"] == "tufts.edu"),
    }
    return {"schema": VERSION, "directory": dict(cohort), "summary": summary, "schools": schools}


def verify(deep=False):
    if deep:
        prior.verify()
        for module in SOURCES:
            module.verify()
    candidate = build()
    require(read_json(SNAPSHOT) == candidate, "program reach changed")
    return candidate


def query(school, *, title=None, metric=EVIDENCE):
    """Generate positive, negative and unmeasured traces under the same ID convention."""
    require(metric in METRICS, "unknown metric")
    matches = [s for s in prior.reach.schools() if s.school == school]
    require(len(matches) == 1, "unknown school")
    item, = matches
    row, support = school_rows(item)
    for pid, program in item.programs.items():
        if title and title.casefold() not in program["name"].casefold():
            continue
        observed = row["counts"][metric] is not None
        yield {"school_id": school, "program_id": pid, "name": program["name"], "degree": program["degree"],
               "directory": program["url"], "metric": metric, "layers": row["layers"],
               "sources": sorted(support[metric][pid]) if observed else None, **provenance()[school]}


def progress_rows():
    for s in read_json(SNAPSHOT)["schools"]:
        yield {"school_id": s["school_id"], "term": "mixed_editions",
               "scenario_id": "curriculum_evidence_by_program", "run_id": VERSION,
               "evidence_type": "real_partial", "status": "reference_only",
               "blocker": "limited_scope_no_individual_check", "coverage": {k: v for k, v in s.items()
                                                                           if k != "school_id"},
               "artifact_path": "university/catalogs/pathways/union/coverage.json"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--deep", action="store_true")
    parser.add_argument("--school")
    parser.add_argument("--title")
    parser.add_argument("--metric", choices=METRICS, default=EVIDENCE)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.school:
        for r in query(args.school, title=args.title, metric=args.metric):
            print(packed(r))
    elif args.out:
        require(not args.out.exists(), "new output required")
        write_json(args.out, build())
    else:
        result = verify(args.deep)
        print(packed({k: result[k] for k in ("directory", "summary")}))
