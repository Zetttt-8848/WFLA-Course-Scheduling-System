"""A bounded protected reassignment test. No administrative registration or timetable claims."""

from pathlib import Path

from ....campus.runner import read
from .. import KEYS, require
from ..events import digest

BASE = Path(__file__).resolve().parent
PLAN = read(BASE / "protocol.json")
ROOT = "4c3dec2ae9e2e3970127c89a5f9d94e17c5f60b37c0f544ab1dba3c56c8b58b4"
require(digest(PLAN) == ROOT, "Changed protected mobility protocol")


def progress_rows():
    from .release import load, rows
    for panel in load():
        yield from rows(panel)
