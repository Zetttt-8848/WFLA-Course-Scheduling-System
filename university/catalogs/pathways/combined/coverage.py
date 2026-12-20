"""Link the initial 24-school evidence audit and five additional school layers."""
from __future__ import annotations

import argparse
from collections import defaultdict
from pathlib import Path

from ...model import packed, read_json, read_rows, write_json
from ...verify import require
from .. import records as native
from ..audit import reach
from ..boston import records as bc
from ..discovery import records as berkeley
from ..samueli import records as ucla
from ..stanford import records as stanford

HERE = Path(__file__).resolve().parent
EXTRA = {native.BU, bc.SCHOOL, berkeley.SCHOOL, stanford.SCHOOL, ucla.SCHOOL}
METRICS = ("evidence", "named_list", "sample", "sample_with_year_code", "sample_with_four_year_codes")
OLD = ("observed", "list_codes", "plan", "year_codes", "all_four_grid")


def fresh(school):
    out = defaultdict(lambda: defaultdict(set))

    def add(metric, pid, url):
        if metric == "sample_with_four_year_codes":
            add("sample_with_year_code", pid, url)
        if metric == "sample_with_year_code":
            add("sample", pid, url)
        if metric != "evidence":
            out["evidence"][pid].add(url)
        out[metric][pid].add(url)

    if school == native.BU:
        for link in read_rows(native.RELEASE / school / "links.jsonl"):
            for u in link["evidence"]:
                add("evidence", link["program_id"], u)
        return out, METRICS[:1]
    if school == stanford.SCHOOL:
        for p in native.read_pages(stanford.RELEASE):
            add("evidence", p["program_id"], p["url"])
            if any(code for s in p["sections"] for group in s.get("lists", [])
                   if group["selector"]["type"] == "course" for _, members in group["children"]
                   for code, units in members):
                add("named_list", p["program_id"], p["url"])
        return out, METRICS[:2]
    if school == bc.SCHOOL:
        by_key = {p["key"]: p for p in native.read_pages(bc.RELEASE)}
        for link in read_rows(bc.RELEASE / "links.jsonl"):
            if link["key"] is None:
                continue
            p = by_key[link["key"]]
            pid = link["program_id"]
            add("evidence", pid, p["url"])
            for sample in p["samples"]:
                add("sample", pid, p["url"])
                named = [any(codes for _, codes, tags in b["items"]) for b in sample["years"]]
                if any(named):
                    add("sample_with_year_code", pid, p["url"])
                if len(named) == 4 and all(named):
                    add("sample_with_four_year_codes", pid, p["url"])
    if school == ucla.SCHOOL:
        for p in native.read_pages(ucla.RELEASE):
            if p["role"] == "tentative":
                continue
            pid = p["program_id"]
            add("sample", pid, p["url"])
            if p["role"] == "transfer":
                if any(c for track in p["tracks"] for b in track["periods"] for _, c, tag in b["cells"]):
                    add("sample_with_year_code", pid, p["url"])
                continue
            years = {b["year"] for b in p["blocks"] if any(c[2] for c in b["cells"])}
            if years:
                add("sample_with_year_code", pid, p["url"])
            if len(years) == 4:
                add("sample_with_four_year_codes", pid, p["url"])
    if school == berkeley.SCHOOL:
        for g in native.read_pages(berkeley.RELEASE, "maps"):
            if g["status"] == "timeline":
                for pid in g["program_ids"]:
                    add("evidence", pid, g["url"])
        for degree in native.read_pages(berkeley.RELEASE, "degrees"):
            for pid in degree["program_ids"]:
                add("evidence", pid, degree["requirements"]["url"])
                for table in degree.get("plan", {}).get("tables", []):
                    url = degree["plan"]["url"]
                    add("sample", pid, url)
                    years = {reach.year_number(b["year"]) for b in table["periods"] if any(
                        c[3] for c in b["cells"])}
                    if years - {None}:
                        add("sample_with_year_code", pid, url)
                    if years >= {1, 2, 3, 4}:
                        add("sample_with_four_year_codes", pid, url)
    return out, ("evidence", *METRICS[2:])


def rows(item):
    school = item.school
    old = item.load().describe()
    result = defaultdict(lambda: defaultdict(set))
    if school in EXTRA:
        require(not old["inputs"], "extension overlaps baseline")
        result, observed = fresh(school)
    else:
        observed = []
        if old["inputs"]:
            for k, prior in zip(METRICS, OLD):
                if old["linked_programs"][prior] is None:
                    continue
                observed.append(k)
                for row in item.query(prior):
                    result[k][row["program_id"]].add(row["url"])
                require(len(result[k]) == old["linked_programs"][prior], "inconsistent baseline")
    ids = set(item.programs)
    require(result["evidence"].keys() <= ids, "unrecognized directory ID")
    for k in METRICS[1:]:
        require(result[k].keys() <= result["evidence"].keys(), "missing source")
    require(result[METRICS[-1]].keys() <= result[METRICS[-2]].keys() <= result["sample"].keys(),
            "sample coverage inconsistency")
    summary = {"school_id": school, "primary": len(item.programs), "expanded_unit": old["expanded_unit"],
               "source_layer": "additional" if school in EXTRA else "initial" if old["inputs"] else None,
               "counts": {k: len(result[k]) if k in observed else None for k in METRICS},
               "modeled_programs": None, "tested_programs": None}
    return summary, result


def build():
    schools = [rows(s)[0] for s in reach.schools()]
    summary = {}
    for k in METRICS:
        counts = [s["counts"][k] for s in schools if s["counts"][k] is not None]
        summary[k] = {"checked_schools": len(counts), "positive_schools": sum(n > 0 for n in counts),
                      "program_ids": sum(counts)}
    return {"schema": "combined-1", "summary": summary, "schools": schools}


def verify():
    reach.verify_inputs()
    require(reach.results() == read_json(reach.HERE / "coverage.json"), "baseline differs")
    native.verify(native.BU, native.RELEASE / native.BU)
    for module in (bc, ucla, stanford, berkeley):
        module.verify()
    require(build() == read_json(HERE / "coverage.json"), "joint counts differ")


def progress_rows():
    """Return release metadata without importing or updating the main run ledger."""
    snapshot = read_json(HERE / "coverage.json")
    prior = read_json(reach.HERE / "coverage.json")
    terms = {p["school_id"]: p["directory_term"] for p in prior["institutions"]}
    for s in snapshot["schools"]:
        yield dict(
            school_id=s["school_id"], term=terms[s["school_id"]] or "undated",
            scenario_id="curriculum_evidence_by_program", run_id=snapshot["schema"],
            evidence_type="real_partial", coverage={k: v for k, v in s.items() if k != "school_id"},
            status="reference_only" if s["source_layer"] else "unverified",
            blocker="mixed_scope_no_individual_check" if s["source_layer"] else "directory_only_in_this_batch",
            artifact_path="university/catalogs/pathways/combined/coverage.json",
        )
    detail = read_json(berkeley.RELEASE / "coverage.json")
    yield dict(
        school_id=detail["school_id"], term=detail["term"] or "undated",
        scenario_id="major_maps_and_degree_requirements", run_id=detail["schema"],
        evidence_type="real_partial", coverage={k: v for k, v in detail.items()
                                               if type(v) is int or k in {"table_checks", "map_statuses"}},
        status="reference_only", blocker="incomplete_course_members_and_unknown_cohort",
        artifact_path="university/catalogs/pathways/discovery/data/coverage.json",
    )


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--school")
    cli.add_argument("--metric", choices=METRICS, default="evidence")
    cli.add_argument("--title", help="case-insensitive title fragment")
    cli.add_argument("--out", type=Path)
    cli.add_argument("--deep", action="store_true")
    args = cli.parse_args()
    if args.deep:
        verify()
    if args.school or args.title:
        for item in reach.schools():
            if args.school and item.school != args.school:
                continue
            summary, support = rows(item)
            for pid, p in item.programs.items():
                if args.title and args.title.casefold() not in p["name"].casefold():
                    continue
                checked = summary["counts"][args.metric] is not None
                print(packed({"school_id": item.school, "program_id": pid, "name": p["name"], "degree": p["degree"],
                              "metric": args.metric, "directory": p["url"],
                              "sources": sorted(support[args.metric][pid]) if checked else None}))
        return
    result = build()
    if args.out:
        require(not args.out.exists(), "new output required")
        write_json(args.out, result)
    else:
        require(result == read_json(HERE / "coverage.json"), "joint counts differ")
    print(packed(result["summary"]))


if __name__ == "__main__":
    main()
