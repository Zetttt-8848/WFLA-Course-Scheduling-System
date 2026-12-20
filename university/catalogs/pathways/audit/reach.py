"""Reconcile public counts and deduplicate the evidence associated with primary program IDs."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from pathlib import Path
import re

from ...model import BASE, UNIT_LINKS, packed, read_json, read_rows, write_json
from ...plans import records as plans
from ...requirements import mit
from ...requirements.leaf import records as leaf, grids as extra
from ...verify import require, verify as verify_directory
from .. import records as native
from ..branches import records as branches

HERE = Path(__file__).resolve().parent
NATIVE = {"caltech.edu", "dartmouth.edu", "ucsd.edu"}
NUMBER = {"freshman": 1, "sophomore": 2, "junior": 3, "senior": 4, "first": 1,
          "second": 2, "third": 3, "fourth": 4, "fifth": 5, "sixth": 6}
LABELS = {
    "observed": "官方页",
    "context_codes": "正文提及",
    "list_codes": "课程行",
    "plan": "培养表",
    "plan_codes": "培养表课号",
    "year_codes": "年级课号",
    "all_four_grid": "单表四年",
    "all_four_page": "同页四年",
    "list_and_year": "同页课程行及年级课号",
}


def year_number(value):
    if not value:
        return None
    match = re.fullmatch(r"year ([1-6])", value.lower())
    if match:
        return int(match[1])
    token = re.sub(r"(?:-| )year(?: \(for (?:project|thesis)\))?$", "", value.lower())
    return NUMBER.get(token)


def period_years(plan):
    if "stages" in plan:  # Caltech terms use one column per quarter, not one row per quarter.
        for stage in plan["stages"]:
            yield year_number(stage["year"]), sum(len(r[1]) for r in stage["rows"])
    else:
        for b in plan["periods"]:
            yield year_number(b["year"]), sum(len(c[4]) for c in b["cells"])


def published(info, sources):
    n = info["official_total"]
    if n is None:
        return None
    source_id, at = info["official_locator"].split("#", 1)
    source = sources[source_id]
    require(source["announced"] == n and source["school_id"] == info["school_id"], "untraceable figure")
    comparison = "different_scope"
    reference = None
    if info["comparable"]:
        comparison, reference = "primary_entries", info["verified_programs"]
    elif info["school_id"] == "princeton.edu":
        comparison, reference = "distinct_titles", info["distinct_titles"]
    elif info["school_id"] == "cmu.edu":
        comparison = "primary_plus_related"
        reference = info["verified_programs"] + info["context_listings"]
    if reference is not None:
        require(reference == n, "published measure no longer reconciles")
    return {"count": n, "measure": info["official_measure"], "source_id": source_id,
            "locator": at, "url": source["url"], "accessed": source["accessed"],
            "source_term": source["term"], "comparison": comparison, "matching_count": reference,
            "comparable_to_primary_entries": info["comparable"]}


class School:
    """Keep each (source URL, digest) distinct and count program IDs only once in a given measure."""
    def __init__(self, info, sources, units):
        self.info = info
        self.school = s = info["school_id"]
        self.programs = {p["program_id"]: p for p in plans.candidates(s)}
        self.unit_ids = {pid for pid, p in self.programs.items() if any(
            units[u]["kind"] in UNIT_LINKS for u in p["unit_ids"])}
        require(len(self.programs) == info["verified_programs"], "primary count")
        require(len(self.unit_ids) == info["mapped_programs"], "unit count")
        self.expanded_units = set(self.unit_ids)
        self.public = published(info, sources)
        self.inputs = []
        self.pages = {}
        self.metrics = Counter()

    def add(self, p, ids):
        require(set(ids) <= self.programs.keys(), "unknown program identifier")
        require(p["sha256"] and p["accessed"], "missing observed source")
        node = self.pages.setdefault(p["url"], {"hash": p["sha256"], "programs": set(),
                                               "flags": {"observed"}, "periods": set()})
        require(node["hash"] == p["sha256"], "conflicting snapshots of one URL")
        node["programs"].update(ids)
        return node

    def grids(self, node, plans_):
        for g in plans_:
            self.metrics["grids"] += 1
            node["flags"].add("plan")
            years = set()
            for yr, count in period_years(g):
                self.metrics["plan_code_occurrences"] += count
                if count:
                    node["flags"].add("plan_codes")
                    if yr:
                        years.add(yr)
                        node["flags"].add("year_codes")
            if years >= {1, 2, 3, 4}:
                node["flags"].add("all_four_grid")
            node["periods"].update(years)

    def courseleaf(self, p):
        if p["status"] in {"not_observed", "different_edition"}:
            return
        node = self.add(p, p["program_ids"])
        count = sum(len(r[3]) for t in p["tables"] for r in t["rows"] if r[1] == "code")
        self.metrics["courseleaf_code_rows_occurrences"] += count
        if count:
            node["flags"].add("list_codes")
        if any(r[2] for b in p["context"] for r in b["rows"]):
            node["flags"].add("context_codes")
        self.grids(node, p.get("plans", []))

    def load(self):
        s = self.school
        if s in leaf.ALL:
            self.inputs.append("requirements/leaf/programs")
            for p in leaf.read_school(s):
                self.courseleaf(p)
            origin = plans.RELEASE if s in plans.TARGETS else extra.RELEASE
            self.inputs.append(origin.relative_to(BASE).as_posix())
            for p in (plans.read_school(s) if s in plans.TARGETS else leaf.read_school(s, origin)):
                if not p["plans"]:
                    continue
                ids = [p["program_id"]] if "program_id" in p else p["program_ids"]
                require(p["url"] in self.pages and set(ids) <= self.pages[p["url"]]["programs"], "orphan plan")
                self.grids(self.add(p, ids), p["plans"])
        if s in branches.INDEX:
            self.inputs.append("pathways/branches/data/" + s)
            for p in native.read_pages(branches.RELEASE / s):
                self.courseleaf(p)
        if s == mit.SCHOOL:
            self.inputs.append("requirements/mit-data")
            refs = read_json(mit.TARGET / "sources.json")
            for p in read_rows(mit.TARGET / "charts.jsonl"):
                node = self.add(refs[p["source"]], p["program_ids"])
                count = sum(len(r.get("all", [])) for t in p["tables"] for r in t["rows"])
                self.metrics["mit_chart_occurrences"] += count
                if count:
                    node["flags"].add("list_codes")
        if s in NATIVE:
            self.inputs.append("pathways/data/" + s)
            by_url = defaultdict(list)
            for lk in read_rows(native.RELEASE / s / "links.jsonl"):
                if lk["new_units"] and lk["scope"] != "department_review":
                    self.expanded_units.add(lk["program_id"])
                for url in lk["evidence"]:
                    by_url[url].append(lk["program_id"])
            for p in native.read_pages(native.RELEASE / s):
                if p["url"] not in by_url or p["status"] != "public_html":
                    continue
                node = self.add(p, by_url[p["url"]])
                self.grids(node, p.get("grids", []))
                if any(r[2] for r in p.get("observations", [])):
                    node["flags"].add("context_codes")
        return self

    def evidence(self):
        for url, page in self.pages.items():
            flags = set(page["flags"])
            if page["periods"] >= {1, 2, 3, 4}:
                flags.add("all_four_page")
            if flags >= {"list_codes", "year_codes"}:
                flags.add("list_and_year")
            yield url, flags, page

    def describe(self):
        subsets = {label: set() for label in LABELS}
        for _, flags, page in self.evidence():
            for f in flags:
                subsets[f].update(page["programs"])
        for sub, sup in (("all_four_grid", "all_four_page"), ("all_four_page", "year_codes"),
                         ("year_codes", "plan_codes"), ("plan_codes", "plan"),
                         ("list_and_year", "list_codes"), ("list_and_year", "year_codes")):
            require(subsets[sub] <= subsets[sup], "impossible coverage")
        for ids in subsets.values():
            require(ids <= subsets["observed"] <= self.programs.keys(), "unobserved attribution")
        require(self.unit_ids <= self.expanded_units <= self.programs.keys(), "invalid unit expansion")
        checked = set(LABELS)
        if self.school == mit.SCHOOL:
            checked = {"observed", "list_codes"}
        elif self.school in NATIVE:
            checked = (set(LABELS) - {"list_codes", "list_and_year"} if self.school == native.CAL
                       else {"observed", "context_codes"})
        require(all(not subsets[k] for k in set(LABELS) - checked), "undeclared metric")
        return {
            "school_id": self.school, "directory_term": self.info["term"], "published": self.public,
            "directory_entries": len(self.programs), "distinct_titles": self.info["distinct_titles"],
            "related_entries": self.info["context_listings"], "directory_unit": len(self.unit_ids),
            "expanded_unit": len(self.expanded_units), "inputs": self.inputs,
            "linked_programs": {f: len(subsets[f]) if f in checked else None for f in LABELS} if self.inputs else None,
            "inspected_urls": len(self.pages) if self.inputs else None,
            "unlinked_urls": sum(not p["programs"] for p in self.pages.values()) if self.inputs else None,
            "inventory_metrics": dict(self.metrics) if self.inputs else None,
            "modeled_programs": None, "tested_programs": None,
        }

    def query(self, metric):
        for url, flags, page in self.evidence():
            if metric not in flags:
                continue
            for pid in sorted(page["programs"]):
                yield {"program_id": pid, "title": self.programs[pid]["name"], "url": url,
                       "years_with_code": sorted(page["periods"]), "sha256": page["hash"]}


def schools():
    sources = {s["source_id"]: s for s in read_json(BASE / "sources.json")}
    units = {u["unit_id"]: u for u in read_rows(BASE / "units.jsonl")}
    for info in read_json(BASE / "coverage.json"):
        yield School(info, sources, units)


def results():
    data = [s.load().describe() for s in schools()]
    entries = [s["linked_programs"] for s in data if s["linked_programs"] is not None]
    metrics = sum((Counter(s["inventory_metrics"] or {}) for s in data), Counter())
    summary = {k: sum(s[k] for s in data) for k in ("directory_entries", "directory_unit", "expanded_unit")}
    summary.update({"schools": len(data), "schools_with_inputs": len(entries),
                    "published_counts": sum(s["published"] is not None for s in data),
                    "comparable_primary": sum(bool(s["published"] and s["published"][
                        "comparable_to_primary_entries"]) for s in data),
                    "entries_per_metric": {k: sum(s[k] for s in entries if s[k] is not None) for k in LABELS},
                    "schools_checked": {k: sum(s[k] is not None for s in entries) for k in LABELS},
                    "schools_per_metric": {k: sum(bool(s[k]) for s in entries) for k in LABELS},
                    "inventory_metrics": dict(metrics)})
    return {"schema": "program-reach-1", "summary": summary, "institutions": data}


def verify_inputs():
    verify_directory()
    plans.verify()
    leaf.verify()
    extra.verify()
    mit.validate()
    for s in sorted(NATIVE):
        native.verify(s, native.RELEASE / s)
    for s in sorted(branches.INDEX):
        branches.verify(s, branches.RELEASE / s)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--school")
    parser.add_argument("--metric", choices=sorted(LABELS), default="all_four_grid")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--deep", action="store_true")
    args = parser.parse_args()
    if args.deep:
        verify_inputs()
    if args.school:
        item = next((s for s in schools() if s.school == args.school), None)
        if not item:
            parser.error("unknown school_id")
        item.load()
        print(packed(item.describe()))
        for row in item.query(args.metric):
            print(packed(row))
        return
    r = results()
    if args.out:
        require(not args.out.exists(), "choose a new output file")
        write_json(args.out, r)
    else:
        require(read_json(HERE / "coverage.json") == r, "program coverage changed")
    print(packed(r["summary"]))


if __name__ == "__main__":
    main()
