"""Independently reconstruct the delta from the admission ID and selected facts.

The checks share the stored official observations. They do not establish actual
course offerings, the authenticity of a student's choices, or any enrollment.
"""
from __future__ import annotations

from collections import Counter
import csv
from urllib.parse import urlsplit

from ...model import BASE, read_json, read_rows
from ...verify import require
from ..reach14 import coverage as old
from . import usc


def recount():
    with old.SNAPSHOT.with_name("remaining.csv").open(encoding="utf-8", newline="") as f:
        gaps = list(csv.DictReader(f))
    latest = read_rows(usc.ROOT / "review.jsonl")
    prior = {row["program_id"]: row for row in gaps}
    rows = {row["program_id"]: row for row in latest}
    require(len(prior) == len(rows) == len(latest) == len(gaps) == 10 and prior.keys() == rows.keys(),
            "incomplete review set")
    require(Counter(r["status"] for r in latest) == {"linked": 1, "unresolved": 7, "excluded": 1,
                                                       "index_only": 1}, "incorrect status counts")
    admitted, = [r for r in read_rows(BASE / "programs" / "usc.edu.jsonl")
                 if r["name"] == "Architecture and Inventive Technologies (BS)"]
    pid = admitted["program_id"]
    require(admitted["degree"] == "BS" and admitted["url"] == prior[pid]["directory_url"] and
            prior[pid]["status"] == "unresolved" and rows[pid]["status"] == "linked" and
            rows[pid]["access"] == "page_object" and all(rows[p]["status"] == prior[p]["status"]
            for p in prior if p != pid), "unrelated admissions ID")
    source = read_json(usc.ROOT / "facts.json")
    url = rows[pid]["url"]
    require(source["source"] == url == "https://arch.usc.edu/bachelor-of-science-in-architecture-and-inventive-technologies"
            and source["program_id"] == pid and source["edition"] == "2026-27", "source identity")
    terms = source["terms"]
    labels = [(t["year"], t["semester"]) for t in terms]
    require(len(set(labels)) == len(terms) == 8 and [t["units"] for t in terms] ==
            [17, 17, 15, 18, 18, 18, 14, 11] and sum(t["line_count"] for t in terms) == 37,
            "school sample load differs")
    annual = {}
    for t in terms:
        y = t["year"]
        annual[y] = annual.get(y, 0) + t["units"]
        target = urlsplit(t["course_url"])
        require(t["semester"] in (1, 2) and target.scheme == "https" and target.netloc == "arch.usc.edu"
                and target.path.split("/")[1] == "courses" and
                target.path.split("/")[-1].split("-")[0].upper() == t["example_number"],
                "unlinked school course number")
    require(annual == {1: 34, 2: 33, 3: 36, 4: 25} and sum(annual.values()) == source["degree_units"] == 128
            and [source[k] for k in ("core_and_major_electives", "general_education", "free_electives")] ==
            [74, 48, 6], "different standard path")
    evidence, named, sample, year, four = old.METRICS
    result = {(evidence, pid, url)}
    if len(set(source["core_examples"])) >= 2:
        result.add((named, pid, url))
    # No named academic season occurs in this plan. Require at least two such
    # year/season cells in a single table before crediting a v14-style sequence.
    dated = {(t["year"], t["semester"]) for t in terms if t["example_number"]
             and t["semester"] in {"fall", "spring", "summer", "winter"}}
    if len(dated) >= 2:
        result.update({(sample, pid, url), (year, pid, url)})
        if {y for y, _ in dated} == {1, 2, 3, 4}:
            result.add((four, pid, url))
    return result


def reconcile(before, after):
    require(before["schema"] == "program-reach-41-v14" and after["schema"] == "program-reach-41-v15",
            "wrong baseline")
    require(after["directory"] == {**before["directory"], "no_link_in_scope": 9, "evidence_without_sample": 2907} and
            after["directory"]["primary"] == 4332, "directory denominator changed")
    require(len(before["schools"]) == len(after["schools"]) == 41, "school count changed")
    for previous, current in zip(before["schools"], after["schools"], strict=True):
        if previous["school_id"] != "usc.edu":
            require(previous == current, "unrelated campus changed")
            continue
        require(current["counts"] == dict(zip(old.METRICS, [207, 63, 154, 153, 98], strict=True),
                                          no_link_in_scope=0, evidence_without_sample=53),
                "unexpected USC counts")
        require(current["layers"] == previous["layers"] + ["reach15"] and
                current["supplements"] == previous["supplements"] +
                [{"artifact": "university/catalogs/pathways/reach15/evidence.md", "period": "2026-27"}],
                "unverified provenance")
        require(current == {**previous, **{key: current[key] for key in ("layers", "supplements", "counts")}},
                "changed directory metadata or campus validation")
    for metric, expected in zip(old.METRICS, (4323, 3070, 1416, 1069, 611), strict=True):
        counts = [s["counts"][metric] for s in after["schools"] if s["counts"][metric] is not None]
        require(after["summary"][metric] == {**before["summary"][metric], "program_ids": expected} and
                sum(counts) == expected and len(counts) == before["summary"][metric]["checked_schools"],
                "inconsistent total or reviewed scope")
