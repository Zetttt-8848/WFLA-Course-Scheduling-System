"""Refresh the reviewed URL manifest into a separate candidate directory.

  python -m university.catalogs.harvest --fetch
  python -m university.catalogs.harvest --replay

Cache files are never release artifacts. Review changes in year, pagination,
academic-unit structure and exclusions before promoting any refresh.
"""
from __future__ import annotations

import argparse
from datetime import datetime
from pathlib import Path
import time
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET

from . import extract
from .model import (BASE, SCHEMA, Inventory, digest, packed, read_json, summarize,
                    write_json, write_rows)


def sitemap(p, s, refs):
    """Cross-check the official Stanford program page census against its sitemap."""
    refs["stanford_major_links"] = {
        t.text for t in s.findall(".//{*}loc") if t.text and
        extract.match(r"^https://bulletin\.stanford\.edu/programs/undergraduate/[^/]+/(bachelor[^/]+)$", t.text)
    }


def fetch(url, directory):
    domain = urlsplit(url).hostname
    if not domain or not domain.endswith(".edu") or urlsplit(url).scheme not in {"http", "https"}:
        raise ValueError(f"not a public university URL: {url}")
    target = directory / (digest(url.encode()) + ".html")
    if target.exists():
        return target
    request = Request(url, headers={"User-Agent": "UniversityCoursePlanning/1.0 (undergraduate program listing)"})
    time.sleep(1.5)
    with urlopen(request, timeout=40) as response:
        resolved = urlsplit(response.geturl())
        if not resolved.hostname or not resolved.hostname.endswith(".edu"):
            raise ValueError(f"unexpected redirect for {url}")
        raw = response.read(9_000_001)
    if len(raw) > 9_000_000 or not raw:
        raise ValueError(f"empty or oversized page: {url}")
    target.write_bytes(raw)
    return target


def build(manifest, registry, indexed, paths, *, replay=False):
    from bs4 import BeautifulSoup

    db = Inventory()
    refs = {}
    for spec in manifest:
        key, parser, url = spec["source_id"], spec["parser"], spec["url"]
        school = key.split("/")[0]
        term = spec.get("term", registry[school]["term"])
        if parser == "indexed":
            facts = indexed[key]
            if facts["url"] != url:
                raise ValueError(f"indexed source mismatch: {key}")
            data = facts["values"]
            fingerprint = digest(packed(data).encode())
            accessed = facts["accessed"]
            method = "reviewed_indexed_labels"
            title = spec["table"]
        else:
            target = paths[key]
            raw = target.read_bytes()
            accessed = datetime.fromtimestamp(target.stat().st_mtime).date().isoformat()
            fingerprint = digest(raw)
            if parser == "sitemap":
                data = ET.fromstring(raw)
                title = "Bulletin sitemap"
                method = "public_xml"
            else:
                data = BeautifulSoup(raw.decode("utf-8"), "lxml")
                title = extract.txt(data.title)
                method = "public_html"
                if not title or "Access Denied" in title:
                    raise ValueError(f"missing official title: {key}")
        if replay:
            if fingerprint != spec["sha256"]:
                raise ValueError(f"cache differs from the reviewed snapshot: {key}")
            accessed = spec["accessed"]
        meta = dict(source_id=key, school_id=school, url=url, table=title, fields=spec["fields"],
                    term=term, accessed=accessed, method=method, parser=parser, schema=SCHEMA,
                    sha256=fingerprint, status="observed_directory", measure="directory_entries")
        p = db.source(meta)
        parser_fn = sitemap if parser == "sitemap" else getattr(extract, parser)
        parser_fn(p, data, refs)
        meta["observations"] = p.seen
        claim = registry[school].get("total_locator", "")
        if claim.startswith(key + "#"):
            statement = registry[school]["statement"]
            if statement not in extract.txt(data):
                raise ValueError(f"announced total changed: {key}")
            meta["announced"] = registry[school]["total"]
        references = {"path_map", "sitemap", "columbia_units", "columbia_programs", "indexed", "usc",
                      "penn_college", "duke_subjects", "brown_contacts", "facts", "yale_subjects", "unc_units",
                      "caltech_divisions", "virginia_schools", "princeton_units"}
        if not p.seen and parser not in references:
            raise ValueError(f"no listings extracted from {key}")
    if "stanford_major_links" in refs:
        actual = {p["url"] for p in manifest if p["parser"] == "stanford"}
        if actual != refs["stanford_major_links"]:
            raise ValueError("Stanford sitemap changed. Review degree page additions and removals.")
    return db


def emit(db, registry, target):
    target.mkdir(parents=True, exist_ok=True)
    sources = list(db.sources.values())
    rows = sorted(db.programs.values(), key=lambda r: (r["school_id"], r["name"], r["program_id"]))
    units = sorted(db.units.values(), key=lambda r: (r["school_id"], r["name"], r["unit_id"]))
    (target / "programs").mkdir(exist_ok=True)
    for school in registry:
        write_rows(target / "programs" / (school + ".jsonl"),
                   (row for row in rows if row["school_id"] == school))
    write_rows(target / "units.jsonl", units)
    write_json(target / "sources.json", sources)
    coverage = summarize(registry, rows, units, sources)
    write_json(target / "coverage.json", coverage)
    print(f"{len(coverage)} schools, {len(rows)} directory labels, "
          f"{sum(r['verified_programs'] for r in coverage)} primary listings, {len(units)} unit labels")
    return coverage


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--fetch", action="store_true", help="retrieve reviewed public URLs not already cached")
    mode.add_argument("--replay", action="store_true", help="require a byte-identical local raw cache")
    parser.add_argument("--cache", type=Path, default=Path("tmp/catalogs/cache"))
    parser.add_argument("--out", type=Path, default=Path("tmp/catalogs/candidate"))
    args = parser.parse_args()
    if args.out.resolve() == BASE or args.cache.resolve().is_relative_to(BASE):
        parser.error("choose a separate candidate and cache under tmp/")
    manifest = read_json(BASE / "sources.json")
    registry = read_json(BASE / "registry.json")
    indexed = read_json(BASE / "indexed.json")
    args.cache.mkdir(parents=True, exist_ok=True)
    paths = {}
    for spec in manifest:
        if spec["parser"] != "indexed":
            url = spec["url"]
            target = fetch(url, args.cache) if args.fetch else args.cache / (digest(url.encode()) + ".html")
            if not target.exists():
                parser.error(f"missing cache for {spec['source_id']}")
            paths[spec["source_id"]] = target
    db = build(manifest, registry, indexed, paths, replay=args.replay)
    emit(db, registry, args.out)


if __name__ == "__main__":
    main()
