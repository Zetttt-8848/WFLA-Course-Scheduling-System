"""Data contract for the public undergraduate inventory. No scraping dependencies."""
from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path
from urllib.parse import urljoin, urlsplit
import re
import unicodedata

BASE = Path(__file__).resolve().parent
SCHEMA = "ug-directory-1"
PRIMARY = frozenset({"major", "degree", "degree_track", "concentration", "joint"})
RELATED = frozenset({"minor", "certificate", "track", "secondary", "premajor", "undeclared",
                     "inactive", "unresolved", "outside", "special"})
UNIT_TYPES = frozenset({"school", "division", "department", "subject", "section", "code"})
UNIT_LINKS = frozenset({"school", "division", "department", "subject"})


def clean(label):
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", label)
                  .replace("\u200b", "").replace("\ufeff", "").replace("\xad", "")).strip()


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def packed(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def identifier(school, category, *parts):
    return school + "/" + category + "/" + digest(packed(parts).encode())[:20]


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path, data):
    path.write_bytes((json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode())


def write_rows(path, rows):
    path.write_bytes("".join(packed(row) + "\n" for row in rows).encode())


def read_rows(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def public_url(base, href):
    if not href:
        return base
    target = urljoin(base, href.strip())
    parsed = urlsplit(target)
    if parsed.scheme not in {"https", "http"} or not parsed.hostname or parsed.username:
        return base
    if not parsed.hostname.endswith(".edu") or parsed.query:
        return base
    return target


def program_key(row):
    # Stable across reordering, including on paginated pages. Two campuses or two
    # degree variants can share a title. URL and code disambiguate other homonyms.
    return identifier(row["school_id"], "p", row["name"], row["degree"], row["kind"],
                      row["code"], row["campus"], row["identity"])


class Inventory:
    def __init__(self):
        self.programs = {}
        self.units = {}
        self.sources = {}

    def source(self, metadata):
        source_id = metadata["source_id"]
        if source_id in self.sources:
            raise ValueError(f"duplicate source {source_id}")
        self.sources[source_id] = metadata
        return Page(self, source_id, metadata["url"])


class Page:
    def __init__(self, inventory, key, url):
        self.inventory = inventory
        self.source_id = key
        self.school_id = key.split("/")[0]
        self.url = url
        self.seen = 0

    def unit(self, name, kind="school", *, parent=None, href=None, locator=None):
        name = clean(name)
        if not name or kind not in UNIT_TYPES:
            raise ValueError(f"{self.source_id}: bad academic unit {name}/{kind}")
        key = identifier(self.school_id, "u", kind, name, parent)
        entry = self.inventory.units.setdefault(key, {
            "school_id": self.school_id, "unit_id": key, "name": name, "kind": kind,
            "parent_id": parent, "url": public_url(self.url, href), "source_id": self.source_id,
            "locator": clean(locator or name), "status": "directory_label",
        })
        return entry["unit_id"]

    def add(self, name, kind="major", degree=None, *, units=(), code=None, href=None,
            locator=None, identity=None, campus=None, note=None):
        name, degree = clean(name), clean(degree) if degree else None
        if not name or kind not in PRIMARY | RELATED:
            raise ValueError(f"{self.source_id}: bad program {name}/{kind}")
        self.seen += 1
        url = public_url(self.url, href)
        row = {
            "school_id": self.school_id, "name": name, "kind": kind, "degree": degree,
            "code": clean(code) if code else None, "campus": campus,
            "identity": identity if identity is not None else (url if url != self.url else ""),
            "url": url, "unit_ids": sorted(set(u for u in units if u)), "source_id": self.source_id,
            "locator": clean(locator or name), "status": "verified_listing" if kind in PRIMARY else "context",
        }
        if note:
            row["note"] = clean(note)
        key = row["program_id"] = program_key(row)
        old = self.inventory.programs.get(key)
        if old is not None:
            old["unit_ids"] = sorted(set(row["unit_ids"]) | set(old["unit_ids"]))
            if (old["source_id"], old["locator"]) != (row["source_id"], row["locator"]):
                ref = {"source_id": self.source_id, "locator": row["locator"]}
                if ref not in old.setdefault("also", []):
                    old["also"].append(ref)
        else:
            self.inventory.programs[key] = row


def summarize(registry, programs, units, sources):
    by_unit = {r["unit_id"]: r["kind"] for r in units}
    result = []
    for school, spec in registry.items():
        listings = [p for p in programs if p["school_id"] == school]
        primary = [p for p in listings if p["kind"] in PRIMARY]
        mapped = [p for p in primary if any(by_unit[u] in UNIT_LINKS for u in p["unit_ids"])]
        local = [r for r in units if r["school_id"] == school]
        pages = [s for s in sources if s["school_id"] == school]
        result.append({
            "school_id": school, "scope": spec["scope"], "program_file": f"programs/{school}.jsonl",
            "term": spec["term"], "gaps": spec["gaps"],
            "status": "directory_only",
            "official_total": spec.get("total"), "official_measure": spec.get("measure"),
            "official_locator": spec.get("total_locator"),
            "comparable": spec.get("comparable", False),
            "verified_programs": len(primary), "listed_units": sum(u["kind"] in UNIT_LINKS for u in local),
            "distinct_titles": len({p["name"] for p in primary}),
            "mapped_programs": len(mapped), "multiple_unit_links": sum(len(p["unit_ids"]) > 1 for p in mapped),
            "context_listings": len(listings) - len(primary),
            "kinds": dict(sorted(Counter(p["kind"] for p in listings).items())),
            "unit_kinds": dict(sorted(Counter(u["kind"] for u in local).items())),
            "modeled_programs": None, "tested_programs": None,
            "source_ids": [s["source_id"] for s in pages],
        })
    return result
