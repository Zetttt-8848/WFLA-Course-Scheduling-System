"""Audit Georgetown degree listings, including tagged campus and unit discrepancies."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import date
import gzip
from pathlib import Path
import re
import time
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, urlopen
from urllib.robotparser import RobotFileParser

from ...model import BASE, digest, packed, read_json, read_rows, write_json, write_rows
from ...plans.collect import AGENT, candidates
from ...plans.parse import parse as grids, text
from ...requirements.leaf.tables import parse as tables
from ...verify import require
from ..fetch import CACHE, fetch, file, load
from ..records import provenance, seal

VERSION = "georgetown-bulletin-2026-27-v1"
SCHOOL = "georgetown.edu"
RELEASE = BASE / "pathways/georgetown/data"
INDEX = "https://bulletin.georgetown.edu/programs/"
SFS = "https://sfs.georgetown.edu/academics/undergraduate/majors/"
AMBIGUOUS = ["culture-politics", "international-economics", "international-history", "international-politics"]
DEGREES = {"AB", "BS", "BSN", "BSFS", "BSBA"}
ALIASES = {"eastasianlanguagesandcultures": "eastasianlanguagesandculture",
           "nursing": "bachelorofscienceinnursing"}
SEAL = "30e5d1bae67d7fc2abb61f330b05189fabe347491c55789f141a7ee58b1b0bf6"


def name_key(label):
    return re.sub("[^a-z]", "", label.casefold().replace("&", "and"))


def directory():
    data = candidates(SCHOOL)
    key = {name_key(row["name"]): row for row in data}
    require(len(data) == len(key), "name collision")
    return key


def match(label, index):
    name = name_key(label.rsplit(", ", 1)[0])
    row = index.get(ALIASES.get(name, name))
    return {"program_id": row["program_id"] if row else None, "unit_ids": row["unit_ids"] if row else [],
            "method": ("alias" if name in ALIASES else "normalized") if row else "unresolved"}


def document(raw):
    from lxml import html
    return html.fromstring(raw.decode("utf-8"))


def listing(raw):
    doc = document(raw)
    entries = doc.xpath("//table")[0].xpath(".//tr")[1:]
    require("2026-2027 Edition" in text(doc), "index edition")
    excluded = Counter()
    programs = []
    for i, tr in enumerate(entries, 1):
        first, unit, degree = tr.xpath("./td")
        links = first.xpath(".//a[@href]")
        label = text(links[0]) if links else ""
        if len(degree.xpath("./span")) < 2:
            excluded["degree_missing"] += 1
            continue
        if label.rsplit(", ", 1)[-1] not in DEGREES:
            excluded["other_suffix"] += 1
            continue
        if label.startswith("Post Bachelor") or "(Qatar)" in label:
            excluded["explicit_qatar_or_postbaccalaureate"] += 1
            continue
        target = urljoin(INDEX, links[0].get("href")).removesuffix("index.html")
        require(target.startswith(INDEX) and not urlsplit(target).query, "program host")
        school = text(unit.xpath("./span")[1])
        degree_text = text(degree.xpath("./span")[1])
        mismatch = next((s for s in AMBIGUOUS if target == INDEX + s + "-bsfs/"), None)
        require(("Qatar" in school) == bool(mismatch), "campus review")
        programs.append({"index_row": i, "name": label, "school_label": school,
                         "degree": label.rsplit(", ", 1)[1], "degree_label": degree_text,
                         "degree_conflict": label == "Computer Science, BS",
                         "campus_conflict": bool(mismatch),
                         "sfs_link": SFS + mismatch + "/" if mismatch else None, "url": target})
    return programs, {"body_rows": len(entries), "excluded": dict(excluded)}


def course_content(table):
    return {key: table[key] for key in ("rows", "unit", "groups")}


def table_id(content):
    return digest(packed(content).encode("utf-8"))[:20]


def curriculum(raw, name, bank):
    doc = document(raw)
    require([text(t) for t in doc.xpath("//h1")] == [name], "program title")
    parsed = tables(raw)
    require("edition_unverified" not in parsed["issues"], "program edition")
    links = []
    for table in parsed["tables"]:
        spec = course_content(table)
        ref = table_id(spec)
        require(bank.setdefault(ref, spec) == spec, "table id collision")
        require(table["tab"] == "requirementstextcontainer", "table tab")
        links.append(ref)
    # Headings identify optional pathways only. Do not infer eligibility.
    heads = doc.xpath('//div[@id="requirementstextcontainer"]//*[self::h2 or self::h3 or self::h4 or self::h5]')
    tracks = [[i, text(t)] for i, t in enumerate(heads, 1) if re.search(r"\bconcentrations?\b", text(t), re.I)]
    plans = grids(raw, SCHOOL)
    for plan in plans:
        if name == "Nursing, BSN":
            require(plan["total"] == "0" and all(not cell[2] for term in plan["periods"]
                                                 for cell in term["cells"]), "BSN grid changed")
            plan["noninformative_credit_total"] = True
    return {"tables": links, "context": parsed["context"], "issues": parsed["issues"],
            "concentration_headings": tracks, "plans": plans}


def download(cache, links):
    """Read only public same-host pages. A CA bundle is needed on some Windows installs."""
    import certifi
    import ssl
    require(not cache.resolve().is_relative_to(BASE), "cache outside release required")
    pending = [u for u in links if not file(cache, u).exists()]
    if not pending:
        return
    context = ssl.create_default_context(cafile=certifi.where())
    origin = "https://bulletin.georgetown.edu/"

    def get(u):
        request = Request(u, headers={"User-Agent": AGENT + "/1.0 (undergraduate catalog research)"})
        with urlopen(request, timeout=25, context=context) as response:
            require(response.status == 200 and response.geturl().startswith(origin), "unexpected response")
            raw = response.read(3_000_001)
            require(len(raw) <= 3_000_000, "oversize page")
            return raw

    bot = RobotFileParser()
    bot.parse(get(origin + "robots.txt").decode("utf-8").splitlines())
    for u in pending:
        require(u.startswith(INDEX) and bot.can_fetch(AGENT, u), "public access restrictions")
        time.sleep(max(3, bot.crawl_delay(AGENT) or 0))
        raw = get(u)
        require(b"<html" in raw.lower() and b"2026-2027" in raw, "unexpected page")
        target = file(cache, u)
        target.parent.mkdir(exist_ok=True, parents=True)
        target.write_bytes(gzip.compress(raw, mtime=0))


def sfs_links(cache, programs):
    def links(url):
        return {urljoin(url, v).rstrip("/") for v in document(load(cache, url)).xpath("//a/@href")}

    index = links(SFS)
    for page in programs:
        path = page.get("sfs_link")
        if path:
            require(path.rstrip("/") in index and page["url"].rstrip("/") in links(path),
                    "SFS crosswalk no longer confirmed")


def summary(pages, bank):
    linked = {page["program_id"] for page in pages if page["program_id"]}
    no_conflict = {page["program_id"] for page in pages if page["program_id"] and
                   not page["campus_conflict"] and not page["degree_conflict"]}
    listed = {page["program_id"] for page in pages if page["program_id"] and page["tables"]}
    samples = [(p["program_id"], g) for p in pages for g in p["plans"]]
    assigned = [(pid, {t["year"] for t in g["periods"] if t["year"] and any(c[4] for c in t["cells"])})
                for pid, g in samples]
    year_codes = {pid for pid, years in assigned if pid and years}
    full = {pid for pid, years in assigned if pid and {"First Year", "Second Year", "Third Year",
                                                        "Fourth Year"} <= years}
    row_codes = [c for t in bank.values() for row in t["rows"] for c in row[3]]
    uses = Counter(key for p in pages for key in p["tables"])
    return {"directory": len(directory()), "program_pages": len(pages),
            "degree_suffixes": dict(Counter(page["degree"] for page in pages)),
            "matched_pages": sum(bool(p["program_id"]) for p in pages),
            "linked_directory_ids": len(linked), "linked_clear_ids": len(no_conflict),
            "campus_conflicts": sum(p["campus_conflict"] for p in pages),
            "degree_conflicts": sum(p["degree_conflict"] for p in pages),
            "concentration_headings": sum(len(p["concentration_headings"]) for p in pages),
            "list_pages": sum(bool(p["tables"]) for p in pages), "linked_list_ids": len(listed),
            "tables": sum(uses.values()), "distinct_tables": len(bank),
            "repeated_tables": {k: v for k, v in uses.items() if v > 1},
            "distinct_table_rows": sum(len(x["rows"]) for x in bank.values()),
            "distinct_table_codes": len(set(row_codes)),
            "alternatives": sum(len(t["groups"]) for t in bank.values()),
            "context_rows": sum(len(t["rows"]) for p in pages for t in p["context"]),
            "grids": len(samples), "linked_grid_ids": len({pid for pid, _ in samples if pid}),
            "periods": sum(len(g["periods"]) for _, g in samples),
            "period_cells": sum(len(t["cells"]) for _, g in samples for t in g["periods"]),
            "period_cells_with_codes": sum(bool(c[4]) for _, g in samples for t in g["periods"]
                                            for c in t["cells"]),
            "year_code_ids": len(year_codes), "all_four_year_code_ids": len(full),
            "issues": dict(sum((Counter(p["issues"]) for p in pages), Counter())),
            "modeled_programs": None, "tested_programs": None}


def build(cache, folder, refresh=False):
    require(not folder.exists(), "new destination required")
    if refresh:
        download(cache, [INDEX])
    pages, scope = listing(load(cache, INDEX))
    extra = [INDEX, SFS] + [p["sfs_link"] for p in pages if p["sfs_link"]]
    if refresh:
        fetch(extra[1:], cache)
        download(cache, [p["url"] for p in pages])
    sfs_links(cache, pages)
    previous = {}
    if RELEASE.exists():
        previous = {p["url"]: p for p in read_rows(RELEASE / "sources.jsonl")}

    def source(url):
        row = provenance(url, load(cache, url), file(cache, url), previous.get(url))
        require(not previous or previous.get(url) == row, "public source changed, review before use")
        return row

    bank, index = {}, directory()
    for item in pages:
        item.update(match(item["name"], index))
        item.update(curriculum(load(cache, item["url"]), item["name"], bank))
    sources = [source(u) for u in extra + [p["url"] for p in pages]]
    folder.mkdir(parents=True)
    write_rows(folder / "sources.jsonl", sources)
    write_rows(folder / "pages.jsonl", pages)
    write_rows(folder / "tables.jsonl", [{"id": key, **value} for key, value in bank.items()])
    write_json(folder / "coverage.json", {"school_id": SCHOOL, "edition": "2026-2027", "schema": VERSION,
                                         "scope": scope, "summary": summary(pages, bank), "files": seal(folder)})


def verify(folder=RELEASE):
    require(digest((folder / "coverage.json").read_bytes().replace(b"\r\n", b"\n")) == SEAL,
            "new bulletin version requires review")
    record = read_json(folder / "coverage.json")
    require(record["files"] == seal(folder) and record["schema"] == VERSION, "snapshot mismatch")
    pages = read_rows(folder / "pages.jsonl")
    bank = {t["id"]: course_content(t) for t in read_rows(folder / "tables.jsonl")}
    require(all(k == table_id(t) for k, t in bank.items()), "content ids")
    require(set(bank) == {key for p in pages for key in p["tables"]}, "table references")
    sources = read_rows(folder / "sources.jsonl")
    require({s["url"] for s in sources} ==
            {INDEX, SFS, *(p["sfs_link"] for p in pages if p["sfs_link"]), *(p["url"] for p in pages)},
            "source coverage")
    for source in sources:
        date.fromisoformat(source["accessed"])
        require(re.fullmatch("[0-9a-f]{64}", source["sha256"]), "source identity")
    index = directory()
    for p in pages:
        require(p["degree"] in DEGREES and p["url"].startswith(INDEX), "record scope")
        require(all(p[k] == v for k, v in match(p["name"], index).items()), "directory links")
        require(bool(p["sfs_link"]) == p["campus_conflict"], "campus note")
    for body in bank.values():
        locators = {row[0] for row in body["rows"]}
        for typ, start, items, _ in body["groups"]:
            require(typ in {"or", "menu"} and start in locators and set(items) <= locators, "option group")
    require(len(pages) == len({p["url"] for p in pages}) == len({p["index_row"] for p in pages}), "key")
    scope = record["scope"]
    require(len(pages) + sum(scope["excluded"].values()) == scope["body_rows"], "index denominator")
    report = summary(pages, bank)
    require(report == record["summary"], "counts")
    return report


def progress_rows():
    yield {"school_id": SCHOOL, "term": "2026-27", "scenario_id": "bulletin_degree_paths",
           "run_id": VERSION, "evidence_type": "real_partial", "status": "reference_only",
           "coverage": read_json(RELEASE / "coverage.json")["summary"],
           "blocker": "partial_program_rules_campus_conflicts_no_registration_or_enrollment",
           "artifact_path": "university/catalogs/pathways/georgetown/data/coverage.json"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--cache", type=Path, default=CACHE)
    parser.add_argument("--fetch", action="store_true")
    args = parser.parse_args()
    if args.out:
        build(args.cache, args.out, args.fetch)
    elif args.fetch:
        parser.error("--out required")
    print(packed(verify(args.out or RELEASE)))
