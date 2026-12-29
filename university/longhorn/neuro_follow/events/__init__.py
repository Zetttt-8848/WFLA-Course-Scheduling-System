"""Prospective event screen for the UT advising-path development sample."""

from __future__ import annotations

from pathlib import Path

from ....campus.protocol import digest
from ....campus.runner import read
from .. import KEYS, as_tuple, require

BASE = Path(__file__).resolve().parent
PLAN = read(BASE / "protocol.json")
ROOT = "7ff22add36b4f93ca6ff7ac6bd77d72283cbd918ddcf88e3f999eb7b78d956aa"
require(digest(PLAN) == ROOT, "Changed event protocol")
STAGES = tuple(PLAN["stages"])
PENDING = ("p95_ticket", "p95_review", "p97_calendar", "p98_change", "p92_unresolved", "p99_clash")


def complies(candidate, reference):
    return all(a <= b for a, b in zip(candidate, reference, strict=True))


def progress_rows():
    from .release import load, rows
    for panel in load():
        yield from rows(panel)
