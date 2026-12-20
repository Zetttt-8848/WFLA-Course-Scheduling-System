"""Offline section choice for one campus and term. Standard library, Python 3.10+.

Each demand has alternative bundles. Each bundle includes ALL of its meetings,
possibly with separate dates or components. No seats or enrollments inferred.
"""
from __future__ import annotations
from dataclasses import dataclass
from datetime import date, timedelta
from functools import lru_cache
from typing import Iterable, Mapping

DAYS = "MTWRFSU"

def minute(value: str) -> int:
    if len(value) != 5 or value[2] != ":" or not (value[:2]+value[3:]).isdigit():
        raise ValueError("Time must be HH:MM")
    h, m = int(value[:2]), int(value[3:])
    if h >= 24 or m >= 60:
        raise ValueError("Invalid local time")
    return h * 60 + m

@dataclass(frozen=True)
class Meeting:
    days: str
    start: int
    end: int
    first: date
    last: date
    omit: frozenset[date] = frozenset()

    def __post_init__(self):
        if not (self.days and set(self.days) <= set(DAYS) and
                len(self.days) == len(set(self.days)) and
                0 <= self.start < self.end <= 1440 and self.first <= self.last):
            raise ValueError("Check meeting days, time interval and dates")
        if not self.dates():
            raise ValueError("Meeting has no occurrences")

    @classmethod
    def read(cls, row):
        return cls(row["days"], minute(row["start"]), minute(row["end"]),
                   date.fromisoformat(row["first"]), date.fromisoformat(row["last"]),
                   frozenset(date.fromisoformat(d) for d in row.get("omit", [])))

    @lru_cache(maxsize=8192)
    def dates(self):
        return frozenset(self.first + timedelta(days=i)
                         for i in range((self.last-self.first).days+1)
                         if DAYS[(self.first.weekday()+i) % 7] in self.days
                         and self.first + timedelta(days=i) not in self.omit)

    def conflicts(self, other, gap=0):
        return (self.end + gap > other.start and other.end + gap > self.start
                and not self.dates().isdisjoint(other.dates()))

@dataclass(frozen=True)
class Bundle:
    ref: str
    meetings: tuple[Meeting, ...]

    def __post_init__(self):
        if not self.ref or not self.meetings:
            raise ValueError("Empty or unscheduled bundles require review")

def insertable(bundle, occupied, gap):
    for i, meeting in enumerate(bundle.meetings):
        if any(meeting.conflicts(old, gap) for old in occupied + bundle.meetings[:i]):
            return False
    return True

def choose(requests: Mapping[str, Iterable[Bundle]], blocked: Iterable[Meeting]=(),
           gap: int=0) -> dict[str, str] | None:
    """Return a full conflict-free witness or None. No dropped requests.
    Incomplete requests are errors. Use only within one local academic calendar.
    """
    if not requests or not isinstance(gap, int) or gap < 0:
        raise ValueError("Expected nonempty request and nonnegative minute gap")
    options = {course: tuple(bundles) for course, bundles in requests.items()}
    if any(not k or not v or len({b.ref for b in v}) != len(v) for k,v in options.items()):
        raise ValueError("Missing alternatives or duplicate IDs within a request")
    order = sorted(options, key=lambda k: len(options[k]))

    def visit(i, occupied, result):
        if i == len(order):
            return result
        key = order[i]
        for b in options[key]:
            if b.ref not in result.values() and insertable(b, occupied, gap):
                found = visit(i+1, occupied+b.meetings, {**result, key:b.ref})
                if found is not None:
                    return found
        return None

    return visit(0, tuple(blocked), {})
