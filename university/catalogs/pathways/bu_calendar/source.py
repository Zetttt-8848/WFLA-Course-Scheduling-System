"""Resolve immutable records and local public captures without fetching any new pages."""
from __future__ import annotations

from collections import defaultdict
import json
from pathlib import Path
from urllib.parse import urlsplit

from ...model import BASE, digest
from ...verify import require

ROOT = Path(__file__).resolve().parent
LINKED = ROOT.parent / "data" / "bu.edu"
SCHOOL = "bu.edu"
BASE_URL = "https://www.bu.edu/academics/"
ORIGINAL = {
    "pages-01.jsonl":"89169900eb28bdb79f667cf64bb22bc64450a4d44a861bb16e6eafbc461618b6",
    "links.jsonl":"18da51b4816585a426487ec974c596bb593926744c98335b401c8ecc4ad1646b",
}


def lines(path):
    data = path.read_bytes().replace(b"\r\n",b"\n")
    if path.name in ORIGINAL:
        require(digest(data) == ORIGINAL[path.name], f"BU baseline changed at {path.name}")
    return [json.loads(r) for r in data.decode("utf-8").splitlines()]


def directory():
    pages = lines(LINKED / "pages-01.jsonl")
    links = lines(LINKED / "links.jsonl")
    programs = {r["program_id"]:r for r in lines(BASE / "programs" / "bu.edu.jsonl")}
    bucket = defaultdict(list)
    for link in links:
        entry = programs[link["program_id"]]
        url, = link["evidence"]
        require(entry["school_id"] == SCHOOL and entry["url"] == url and
                url.startswith(BASE_URL) and urlsplit(url).netloc == "www.bu.edu","Directory link mismatch")
        bucket[url].append(entry)
    require(len({r["program_id"] for r in links}) == len(links) == 202 and
            len(pages) == len(bucket) == 194 and {r["url"] for r in pages} == set(bucket), "BU coverage drift")
    require(all(r["accessed"] == "2026-12-20" and r["status"] == "public_html" and
                r["edition"] is None for r in pages),"Unknown snapshot scope")
    return pages,bucket


def key(url):
    return url.removeprefix(BASE_URL).rstrip("/")


def snapshot(cache, page):
    from ..fetch import load
    raw = load(cache,page["url"])
    require(digest(raw) == page["sha256"], f"Source bytes changed for {page['url']}")
    return raw


def scope(path,programs):
    if path == "cas/programs/classical-studies/ba-ancient-greek":
        return "different_degree_title"
    if path in ("sar/programs/human-physiology/bsms","sar/programs/physical-therapy/bs-dpt"):
        return "undergraduate_stage_only"
    if path in ("cas/programs/majors-and-minors","questrom/programs/undergrad"):
        return "program_index"
    bachelor = {"BA","BS","BFA","BM","BLS","BFA—Design & Production","BFA—Performance"}
    return "bachelor" if all(r["degree"] in bachelor for r in programs) else "mixed_pathway_unparsed"
