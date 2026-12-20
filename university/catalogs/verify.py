"""Check the distributed directory without web access or a scraping environment."""
from __future__ import annotations

from collections import Counter
from datetime import date
import re
from urllib.parse import urlsplit

from .model import (BASE, SCHEMA, PRIMARY, RELATED, UNIT_TYPES, digest, identifier,
                    packed, program_key, read_json, read_rows, summarize)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def seal(folder):
    """Compute the normalized release digest. The raw page hashes live in sources.json."""
    files = [folder / "coverage.json", folder / "units.jsonl", folder / "sources.json"]
    files += sorted((folder / "programs").glob("*.jsonl"))
    return {f.relative_to(folder).as_posix(): digest(f.read_bytes().replace(b"\r\n", b"\n")) for f in files}


def check_rows(rows, units, sources):
    seen = set()
    for r in rows + units:
        sid = r["source_id"]
        school = r["school_id"]
        require(sid in sources and sources[sid]["school_id"] == school, f"invalid source {sid}")
        require(r["name"] and r["locator"] and len(r["name"]) <= 250, f"missing/long title {sid}")
        for field in ("name", "locator"):
            require(not re.search(r"(?:[\r\n<>]|[\w.-]+@[\w.-]+)", r[field]), f"unsafe label {sid}")
        parsed = urlsplit(r["url"])
        require(parsed.scheme in {"http", "https"} and parsed.hostname and
                parsed.hostname.endswith(".edu") and not parsed.username, f"nonacademic URL {sid}")
        if "program_id" in r:
            require(r["kind"] in PRIMARY | RELATED, f"invalid kind {sid}")
            status = "verified_listing" if r["kind"] in PRIMARY else "context"
            require(r["status"] == status, f"wrong scope {sid}")
            key = r["program_id"]
            require(key == program_key(r), f"program identity mismatch {key}")
            for ref in r.get("also", []):
                require(ref["locator"] and sources[ref["source_id"]]["school_id"] == school,
                        f"foreign cross-list {key}")
        else:
            require(r["kind"] in UNIT_TYPES and r["status"] == "directory_label", f"invalid unit {sid}")
            key = r["unit_id"]
            require(key == identifier(school, "u", r["kind"], r["name"], r["parent_id"]),
                    f"unit identity mismatch {key}")
        require(key not in seen, f"duplicate key {key}")
        seen.add(key)
    owners = {u["unit_id"]: u["school_id"] for u in units}
    for r in rows:
        require(r["unit_ids"] == sorted(set(r["unit_ids"])), f"duplicate edge {r['program_id']}")
        for key in r["unit_ids"]:
            require(owners.get(key) == r["school_id"], f"foreign or missing unit {key}")
    for unit in units:
        if unit["parent_id"]:
            require(owners.get(unit["parent_id"]) == unit["school_id"], "foreign or missing parent")


def verify(folder=BASE, *, compare_digest=True):
    registry = read_json(BASE / "registry.json")
    indexed = read_json(BASE / "indexed.json")
    coverage = read_json(folder / "coverage.json")
    pages = read_json(folder / "sources.json")
    sources = {s["source_id"]: s for s in pages}
    require(len(pages) == len(sources), "duplicated source IDs")
    require(len(pages) == len({s["url"] for s in pages}), "duplicated source URLs")
    require(len(registry) == 41, "target school count mismatch")
    require({f.stem for f in (folder / "programs").glob("*.jsonl")} == set(registry), "school shards differ")
    require(set(indexed) == {r["source_id"] for r in pages if r["method"] == "reviewed_indexed_labels"},
            "indexed facts do not match the manifest")
    for key, page in sources.items():
        domain = page["school_id"]
        parsed = urlsplit(page["url"])
        require(domain in registry and key.startswith(domain + "/"), f"foreign source {key}")
        require(parsed.scheme in {"https", "http"} and parsed.hostname and
                (parsed.hostname == domain or parsed.hostname.endswith("." + domain)), f"wrong host {key}")
        require(page["schema"] == SCHEMA and page["fields"] and page["table"], f"incomplete manifest {key}")
        date.fromisoformat(page["accessed"])
        require(re.fullmatch(r"[a-f0-9]{64}", page["sha256"]), f"missing hash {key}")
        if key in indexed:
            entry = indexed[key]
            require(page["sha256"] == digest(packed(entry["values"]).encode()) and page["url"] == entry["url"]
                    and page["accessed"] == entry["accessed"], f"indexed facts changed {key}")
        if page["method"] != "reviewed_indexed_labels":
            require(page["method"] in {"public_xml", "public_html"}, f"invalid access method {key}")
    rows = []
    for school in registry:
        shard = read_rows(folder / "programs" / (school + ".jsonl"))
        require(shard and all(r["school_id"] == school for r in shard), f"invalid shard {school}")
        rows.extend(shard)
    units = read_rows(folder / "units.jsonl")
    check_rows(rows, units, sources)
    require(coverage == summarize(registry, rows, units, pages), "coverage does not match rows")
    for school in coverage:
        key = school["school_id"]
        require(school["gaps"] and school["verified_programs"] > 0, f"incomplete scope {key}")
        require(school["modeled_programs"] is None and school["tested_programs"] is None, "model overclaim")
        total = school["official_total"]
        if total is not None:
            claim = school["official_locator"].split("#")[0]
            require(sources[claim]["announced"] == total and sources[claim]["school_id"] == key,
                    f"unsupported official count {key}")
        if school["comparable"]:
            require(total == school["verified_programs"], f"comparable denominator mismatch {key}")
    if compare_digest:
        require(read_json(BASE / "checksums.json") == seal(folder), "snapshot digest mismatch")
    return {
        "schools": len(coverage), "sources": len(pages),
        "published_totals": sum(s["official_total"] is not None for s in coverage),
        "verified_programs": sum(s["verified_programs"] for s in coverage),
        "mapped_programs": sum(s["mapped_programs"] for s in coverage),
        "context_listings": sum(s["context_listings"] for s in coverage),
        "listed_units": sum(s["listed_units"] for s in coverage),
        "multiple_unit_links": sum(s["multiple_unit_links"] for s in coverage),
        "by_kind": dict(sorted(Counter(r["kind"] for r in rows).items())),
    }


if __name__ == "__main__":
    print(packed(verify()))
