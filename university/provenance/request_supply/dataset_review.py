"""Account for DataCite search coverage without sharing retrieved metadata or records."""

from __future__ import annotations

import argparse
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
import re

from ...campus.protocol import digest
from ..relocations.review import read, require
from .metadata import QUERIES, MAX_PAGES, url

HERE = Path(__file__).resolve().parent
RECORD = HERE / "datacite.json"
DOC = HERE / "DATASETS.md"
DAY = "2026-12-29"
CHECKSUM = "6edf6d7a0da86726ff2575d496aeb3218c7a7b6c48d0462c5549941bfed1877b"
# Descriptions are our own summaries from the published metadata, never inferred school names.
CASES = {
    "10.7280/d11m5q": ("UC Irvine STEM", "Observation of introductory lectures, subsequent enrollments "
                       "and grades. Multiple observed courses per student are possible. No full request history is established."),
    "10.3886/e112547": ("Harvard business course draft", "Replication material for a business-school mechanism. "
                        "Harvard College undergraduate demand is outside the stated setting."),
    "10.5281/zenodo.23169484": ("Course requests and teacher assignments", "An upper secondary school in Finland. "
                                "One XML grouping variant removes 17 students with duplicate choice profiles. "
                                "Both the population mismatch and the removal matter for a person-based audit."),
    "10.7910/dvn/dsobop": ("First-year course preferences", "A conjoint experiment on instructor characteristics. "
                           "A stated preference task cannot establish the set of actual registration attempts."),
    "10.5281/zenodo.21483614": ("Lecturer assignment", "One term describes 25 lecturers, 153 classes, 13 courses "
                                "and ten slots. Other cases are synthetic. No complete set of undergraduate requests is identified."),
    "10.21227/ejj3-q949": ("Teaching links", "Ten years of enrollments and instructor-course links from 2014 to "
                           "2023. Target institution and rejected requests remain unverified."),
    "10.17632/5dss5fw6n9": ("Co-enrollment density", "The description lists 72 groups of six analysis outputs. "
                            "Those 432 files describe model results, with no demonstrated request ledger."),
    "10.5281/zenodo.17129989": ("Exam scheduling", "The metadata describes enrollment relationships, exam "
                                "duration and invigilation. This does not establish instructional time or rejected applications."),
    "10.57760/sciencedb.32845": ("Controlled scheduling collection", "Real, simulated and reduced data are "
                                 "described. Access requires a separate application and approval. No files were requested."),
    "10.17632/zcy6jk32k6": ("Curriculum benchmarks", "Problem sizes range from 140 to 2,000 lectures. "
                            "The description does not establish an intact target campus or original request population."),
    "10.57770/evvoyt": ("Departmental recommendation", "Historical grades and course choices support evaluation in "
                        "one department. A recommendation accuracy score cannot verify complete timetables."),
    "10.17632/ynhxcw4c96": ("Munich course choices", "A discrete choice experiment in a course during 2021–22. "
                            "Neither the population nor the observation type matches this audit."),
    "10.5281/zenodo.23934347": ("MUCE scheduling and revisions", "A Tanzanian undergraduate timetable groups "
                                "students into 100 cohorts. Six timetable versions may inform disruption research. "
                                "The description does not establish requests for a target campus."),
    "10.17635/lancaster/researchdata/279": ("Lancaster approximation", "A year-long timetable was transformed "
                                            "to preserve anonymity. Neither the campus nor the representation "
                                            "matches the required original requests."),
    "10.5281/zenodo.20431702": ("Faculty matching", "The description covers faculty-course links and a survey. "
                                "It does not establish original requests by all undergraduates."),
}


def summarize(folder):
    groups = {}
    seen = set()
    checked = set()
    mentions = defaultdict(list)
    for name, phrases in QUERIES.items():
        pages, ids = [], set()
        for page in range(1, MAX_PAGES + 1):
            file = folder / f"{name}-{page}.json"
            if not file.is_file():
                break
            raw = read(file.resolve())
            require(raw["source"] == url(phrases, page), "Different query or page")
            stamp = datetime.fromisoformat(raw["when"])
            require(stamp.tzinfo is not None, "Missing retrieval time zone")
            checked.add(stamp.astimezone(timezone.utc).date().isoformat())
            values = [r["id"].casefold() for r in raw["rows"]]
            require(all(r["kind"] == "Dataset" for r in raw["rows"]), "Unexpected resource type")
            pages.append(dict(reported=raw["reported"], returned=len(values), doi_digest=digest(sorted(values))))
            ids.update(values)
        groups[name] = dict(pages=pages, distinct=len(ids), doi_digest=digest(sorted(ids)))
        seen.update(ids)
        for k in CASES.keys() & ids:
            mentions[k].append(name)
    return dict(checked=sorted(checked), kind="metadata_only", queries=digest(QUERIES), groups=groups, distinct=len(seen),
                doi_digest=digest(sorted(seen)), reviewed=dict(sorted(mentions.items())))


def validate(x):
    require(set(x) == {"checked", "kind", "queries", "groups", "distinct", "doi_digest", "reviewed"}
            and x["queries"] == digest(QUERIES)
            and x["checked"] == [DAY] and x["kind"] == "metadata_only", "Metadata only")
    require(set(x["groups"]) == set(QUERIES), "Missing search")
    require(set(x["reviewed"]) == set(CASES), "Untraced citation")
    def checksum(t):
        return isinstance(t, str) and re.fullmatch("[0-9a-f]{64}", t)
    def count(t):
        return type(t) is int and t >= 0
    totals = []
    for result in x["groups"].values():
        pages = result["pages"]
        require(set(result) == {"pages", "distinct", "doi_digest"} and len(pages) <= MAX_PAGES
                and checksum(result["doi_digest"]), "Bad query result")
        for p in pages:
            require(set(p) == {"reported", "returned", "doi_digest"} and count(p["reported"])
                    and count(p["returned"]) and p["returned"] <= 100 and checksum(p["doi_digest"]),
                    "Bad page summary")
        n = result["distinct"]
        require(count(n) and n <= sum(p["returned"] for p in pages), "Impossible distinct count")
        totals.append(n)
    require(checksum(x["doi_digest"]) and count(x["distinct"]) and max(totals) <= x["distinct"] <= sum(totals),
            "Impossible union")
    for tags in x["reviewed"].values():
        require(tags and len(set(tags)) == len(tags)
                and all(t in QUERIES and x["groups"][t]["distinct"] > 0 for t in tags), "Untraced source")
    return x


def load():
    data = validate(read(RECORD))
    require(digest(data) == CHECKSUM, "Different search observations")
    return data


def report(x):
    validate(x)
    grouped = x["groups"]
    returned = sum(p["returned"] for r in grouped.values() for p in r["pages"])
    pages = sum(len(r["pages"]) for r in grouped.values())
    received = sum(bool(r["pages"]) for r in grouped.values())
    lines = [
        "# Can open datasets connect demand to teaching supply?", "",
        f"Checked {DAY}. **{len(CASES)} metadata records individually assessed.** None of these descriptions "
        "established a complete original request population for a target campus with same-term permissions, "
        "seat pools, faculty and rooms. This search contributes no campus-level acceptance observations.", "",
        "## Candidate records", "",
        "We selected examples with apparent links to original course choices, real enrollment, teaching "
        "supply or a named target. We evaluated the descriptions and checked the unit of observation. "
        "The links identify the data publisher. No linked data files were opened.", "",
        "| Published record | Search groups | What the description establishes and leaves open |",
        "| --- | --- | --- |",
    ]
    for k, (label, note) in CASES.items():
        tags = ", ".join(x["reviewed"][k])
        lines.append(f"| [{label}](https://doi.org/{k}) | {tags} | {note} |")
    lines.extend([
        "", "## How much did the query return?", "",
        f"The [DataCite](https://api.datacite.org/dois) screen defined {len(QUERIES)} query groups. "
        f"Responses for {received} groups returned {returned:,} rows on {pages} pages with {x['distinct']:,} distinct "
        "case-normalized DOI strings. Versions may have separate identifiers. Broad matches include "
        "irrelevant material. These counts measure retrieval only. They do not represent independent "
        "datasets or a systematic review of every record.", "",
        "The grouped queries apply quoted phrases to titles or descriptions. Each response can contain "
        "up to 100 entries. The total column shows the range of reported query totals across pages. "
        "A dash means no response was retained. The broad pref query includes pre-registration outside "
        "higher education. Its reported total changed during pagination. Some pages were short, and "
        "the first attempt to fetch page 21 failed during the TLS handshake. The retry reported "
        "1,528 total and returned zero rows on page 21, compared with 2,303 reported on page one. "
        "Tallying returned identifiers directly keeps these limitations visible.", "",
        "| Group | Phrases | Pages | Reported total | Returned | Distinct DOI strings |",
        "| --- | --- | ---: | ---: | ---: | ---: |",
    ])
    for name, phrases in QUERIES.items():
        group = grouped[name]
        pages = group["pages"]
        total = [p["reported"] for p in pages]
        display = "–".join(dict.fromkeys([str(min(total)), str(max(total))])) if total else "—"
        rows = sum(p["returned"] for p in pages) if pages else "—"
        n = group["distinct"] if pages else "—"
        lines.append(f"| {name} | {', '.join(phrases)} | {len(pages)} | {display} | {rows} | {n} |")
    lines += [
        "", "## Reproduction", "",
        "The offline check validates the [page summary](datacite.json), fingerprints and DOI-to-query "
        "links. The network command stores only selected metadata fields in a local directory. Reusing "
        "the same directory resumes missing pages. Keep this directory outside the release. The comparison "
        "checks row counts, source queries and hashes of sorted DOI identifiers. Live indexes can change. "
        "A different run requires a fresh review. The program does not update the archival claims.", "",
        "~~~sh", "python -m university.provenance.request_supply.dataset_review",
        "python -m pytest -q university/provenance/request_supply/test_dataset_review.py",
        "python -m university.provenance.request_supply.metadata --out tmp/local-datacite",
        "python -m university.provenance.request_supply.dataset_review --compare tmp/local-datacite", "~~~", "",
        "[Campus-by-campus source review](README.md)", "",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compare", type=Path)
    args = parser.parse_args()
    data = load()
    require(report(data) == DOC.read_text("utf8"), "Report changed")
    if args.compare:
        current = summarize(args.compare)
        require(current["checked"] and data == {**current, "checked": data["checked"]}, "Different DOI retrieval")
    print(data["distinct"], "DOIs,", len(CASES), "individual reviews")
