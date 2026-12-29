"""Freeze the normalized BU facts. Published pages are deliberately kept outside the release."""
from __future__ import annotations

import json

from ...model import digest
from ...verify import require
from . import source

FILE = source.ROOT / "observations.jsonl"
SHA = "eeed3202086f0068e8861bbcbf8364ee6e3c520daa66b67c28d416b074d54d61"


def serialize(items):
    return "".join(json.dumps(item,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n" for item in items)


def build(cache):
    from .extract import extract
    return serialize(extract(cache))


def read():
    raw = FILE.read_bytes().replace(b"\r\n",b"\n")
    require(digest(raw) == SHA, "Local BU extraction changed")
    return [json.loads(s) for s in raw.decode("utf-8").splitlines()]


def verify(cache):
    fresh = build(cache)
    require(digest(fresh.encode()) == SHA and FILE.read_text("utf-8") == fresh,
            "Archived pages no longer reproduce the BU extraction")
