"""Compare the campus sample with a third published list and attributable accounts."""
from __future__ import annotations

from collections import Counter
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
from urllib.parse import urlparse

from ...baseline.replay import population, read


HERE = Path(__file__).parent
VERSION = "national-2027-review-v1"
NOTES = "b9ac944ffb16948a798d2a3d23e089bd008a1ba217cf309a2e2c84f4c7b5eb69"
PRIORITY = ("publisher", "institution", "student_press", "press")
LABEL = {"publisher":"Publisher release", "institution":"University report",
         "student_press":"Student newspaper", "press":"News report"}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def stamp(value):
    data = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",",":")).encode()
    return sha256(data).hexdigest()


def check_ties(mapped, threshold):
    """A complete prefix with competition ranking must advance by the size of each tie."""
    require(all(type(n) is int and n > 0 for n in mapped.values()), "Positive integer rank required")
    sizes = Counter(mapped.values())
    start = 1
    for rank, count in sorted(sizes.items()):
        require(rank == start, "Missing or shifted tied institution")
        start += count
        if rank > threshold:
            return rank
    raise ValueError("Comparison does not extend beyond the cutoff")


def local_table(raw, schools, notes, threshold):
    """Replay a local copy. No online request, credentials or redistribution of source HTML."""
    from bs4 import BeautifulSoup

    meta = notes["comparison"]
    doc = BeautifulSoup(raw, "html.parser")
    tabs = [tag.get_text(" ", strip=True) for tag in doc.select('[role="tab"]')]
    panels = doc.select('[role="tabpanel"]')
    name = notes["category"]
    require(len(tabs) == len(panels) and tabs.count(name) == 1, "Unknown category")
    tables = panels[tabs.index(name)].find_all("table")
    require(len(tables) == 1, "Ambiguous comparison table")
    records = [[c.get_text(" ",strip=True) for c in row.find_all(["th","td"])]
               for row in tables[0].find_all("tr")]
    require(records[0] == ["Institution", f"Rank ({notes['edition']})",
                           f"Rank ({notes['edition']-1})", "Change"], "Unexpected edition or fields")
    require(len(records)-1 == meta["rows_examined"], "Changed number of source records")
    pairs = records[1:]
    require(all(len(p) == 4 and p[1].isascii() and p[1].isdigit() and p[0] for p in pairs)
            and len(set(p[0] for p in pairs)) == len(pairs), "Invalid or duplicate name")
    by_name = {p[0]:int(p[1]) for p in pairs}
    stop = check_ties(by_name, threshold)
    official = {s["en"]:s["domain"] for s in schools}
    require(len(official) == len(schools), "Ambiguous baseline name")
    names = {**official, "MIT":"mit.edu", **{v:k for k,v in notes["excluded_next"].items()}}
    resolved = {}
    for name,rank in by_name.items():
        if rank <= stop:
            require(name in names and names[name] not in resolved, "Unresolved or duplicate identity")
            resolved[names[name]] = rank
    require(stamp(resolved) == meta["domain_map_sha256"], "Comparison map changed")
    return resolved, sha256(raw).hexdigest() == meta["source_file_sha256"]


def review(source=None):
    notes = json.loads((HERE / "observations.json").read_bytes())
    require(notes["schema"] == VERSION and stamp(notes) == NOTES, "Changed notes")
    base, schools = read("ranking.json"), population()
    require(notes["release_date"] == base["published"] and
            notes["publisher_table_verified"] is base["direct_list_verified"] is False and
            str(notes["edition"]) in base["edition"] and notes["category"] in base["edition"],
            "Edition mismatch")
    ranks = {s["domain"]:s["rank"] for s in schools}
    excluded = notes["excluded_next"]
    require(not set(ranks).intersection(excluded), "Wrong cutoff")
    expected = {**ranks, **{key:base["next_rank"] for key in excluded}}
    require(check_ties(expected,base["threshold"]) == base["next_rank"] and
            stamp(expected) == notes["comparison"]["domain_map_sha256"], "Boundary ranks differ")
    identical = None
    if source is not None:
        mapped, identical = local_table(source.read_bytes(), schools, notes, base["threshold"])
        require(mapped == expected, "Changed comparison")
    links = {domain:[] for domain in expected}
    seen = set()
    for name, ref in notes["references"].items():
        url = urlparse(ref["url"])
        require(url.scheme == "https" and url.hostname and ref["url"] not in seen, "Bad reference link")
        seen.add(ref["url"])
        require(ref["kind"] in PRIORITY and ref["locator"] and ref["label"] and
                ref["edition"] in {"release_date","explicit_2027"}, "Unclassified reference")
        if ref["kind"] == "institution":
            require(url.hostname.endswith(".edu"), "University source required")
        if ref["kind"] == "publisher":
            require(ref["url"] == base["sources"]["announcement"], "Publisher source mismatch")
        if ref["publication"] is not None:
            published = date.fromisoformat(ref["publication"])
            require(published <= date.fromisoformat(notes["examined"]), "From the future")
        if ref["edition"] == "release_date":
            require(ref["publication"] in (base["published"],"2026-09-21"), "Ambiguous release")
        for domain, rank in ref["rank"].items():
            require(domain in expected and type(rank) is int and expected[domain] == rank,
                    "Unreconciled rank claim")
            links[domain].append(name)

    index = {s["domain"]:s["en"] for s in schools} | excluded
    result = []
    for domain,n in sorted(expected.items(), key=lambda r:(r[1],index[r[0]])):
        refs = sorted(links[domain], key=lambda x:(PRIORITY.index(notes["references"][x]["kind"]),x))
        require(refs, "Missing campus account")
        best = notes["references"][refs[0]]["kind"]
        result.append(dict(school_id=domain, school=index[domain], rank=n, references=refs,
                           strongest=best, included=domain in ranks))
    return dict(rows=result, notes=notes, baseline=base["sources"], threshold=base["threshold"],
                target=len(schools), next=base["next_rank"], source_byte_match=identical,
                levels=dict(Counter(r["strongest"] for r in result if r["included"])))


def progress_rows():
    result = review()
    for record in result["rows"]:
        if record["included"]:
            yield dict(school_id=record["school_id"], term="edition-2027", scenario_id="ranking_scope",
                       run_id=VERSION, evidence_type="real_partial", status="reference_only",
                       coverage={k:record[k] for k in ("rank","references","strongest")},
                       blocker="membership_only_full_publisher_list_unverified",
                       artifact_path="university/provenance/rank_audit/README.md",
                       N=None, K=None, pass_95=None)
