"""Austin service bounds after conservative follow-up repair. No real seat authority."""

from __future__ import annotations

from pathlib import Path

from ....campus.runner import read
from .. import KEYS, as_tuple, require
from ..events import digest

BASE = Path(__file__).resolve().parent
PLAN = read(BASE / "protocol.json")
ROOT = "fb7f47ba034f6b3f9869b57881bc369bf2dff722f5145e6b561050dca1a8da2e"
require(digest(PLAN) == ROOT, "Changed residual-service protocol")
TIERS = tuple(PLAN["tiers"])


def progress_rows():
    from .release import load, rows
    for panel in load():
        yield from rows(panel)
