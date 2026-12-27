"""Expand dated postings, preserving all colliding claims on the same classroom.

Teaching minutes refer to posted scheduled time. A directory match is not usage
telemetry, registration capacity, or approval to substitute classrooms.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date, timedelta
from itertools import combinations
from pathlib import Path
import json
import re

from ..campus.protocol import digest
from ..policies import load_profiles, teaching_dates
from ..policies.offerings import meetings, rooms, metadata

HERE = Path(__file__).parent
RULE = json.loads((HERE / "protocol.json").read_text("utf8"))
SCHOOL = RULE["school_id"]
TERM = RULE["term"]
QUANTUM = 5
SLOTS = 1440 // QUANTUM
DAY_MASK = (1 << SLOTS) - 1
LEVELS = ("ug", "mixed", "prep", "other", "unknown")


def band(course):
    match = re.fullmatch(r"\S+ (\d{3})", course)
    if not match:
        return "unknown"
    num = int(match[1])
    return "prep" if num < 100 else "ug" if num < 400 else "mixed" if num < 500 else "other"


def minute(s):
    h, m = map(int, s.split(":"))
    if not 0 <= h < 24 or not 0 <= m < 60:
        raise ValueError("Invalid campus clock")
    return 60*h + m


def pattern(first, last):
    """Represent half-open intervals exactly, rejecting misaligned future inputs."""
    if first % QUANTUM or last % QUANTUM or not 0 <= first < last <= 1440:
        raise ValueError("Unrepresentable interval")
    return ((1 << ((last-first)//QUANTUM)) - 1) << (first//QUANTUM)


def minutes(bits):
    return bits.bit_count() * QUANTUM


def row_id(row):
    return f"{row['course']} / {row['ref']} / {row['index']}"


def union(values):
    result = 0
    for value in values:
        result |= value
    return result


def classify(x):
    if not x["room_id"]:
        return "unlisted_location" if x["location_id"] else "unresolved_location"
    if x["clock_status"] != "fixed" or not all(x.get(k) for k in ("days","start","end")):
        return "room_missing_clock"
    if not x["first"] or not x["last"]:
        return "room_missing_dates"
    return "project"


def project(profile, record):
    c = profile["calendar"]
    first = max(record["first"], c["first"])
    last = min(record["last"], c["last"])
    if last < first:
        return 0
    block = pattern(minute(record["start"]), minute(record["end"]))
    base = date.fromisoformat(c["first"])
    occurrences = teaching_dates(profile, record["days"], first, last,
                                 start=record["start"], end=record["end"])
    return union(block << (SLOTS*(date.fromisoformat(day)-base).days)
                 for day in occurrences)


@dataclass(frozen=True, slots=True)
class Bundle:
    key: str
    room: str
    claimants: tuple[str, ...]
    bits: int
    ug: int


def group(room, keys, bits, rows):
    """Take connected components, retaining the exact union, not a convex hull."""
    groups = []
    for key in sorted(keys):
        block = bits[key]
        keep, merged = [], [key]
        for claims, mask in groups:
            if mask & block:
                merged.extend(claims)
                block |= mask
            else:
                keep.append((claims, mask))
        groups = [*keep, (merged, block)]
    for claims, block in groups:
        claims = tuple(sorted(claims))
        ug = union(bits[k] for k in claims if band(rows[k]["course"]) == "ug")
        yield Bundle(claims[0], room, claims, block, ug)


def overlap_label(a, b, bits):
    if bits[row_id(a)] != bits[row_id(b)]:
        return "partial_overlap"
    if a["course"] == b["course"]:
        return "same_course"
    if b["course"] in a["cross_list"] or a["course"] in b["cross_list"]:
        return "catalog_link"
    return "simultaneous"


def source():
    places = list(rooms(SCHOOL))
    records = list(meetings(SCHOOL))
    profile = load_profiles()[SCHOOL]
    if profile["term"] != TERM or metadata(SCHOOL)["term"] != TERM:
        raise ValueError("Term mismatch")
    return places, records, profile


class Calendar:
    def __init__(self, inputs=None):
        places, records, profile = inputs or source()
        self.profile = profile
        self.rooms = {p["room_id"]:p for p in places}
        self.rows = {row_id(r):r for r in records}
        if len(self.rooms) != len(places) or len(self.rows) != len(records):
            raise ValueError("Duplicate room or offering row")
        self.input_hash = digest([places, records, profile])
        c = profile["calendar"]
        start, stop = map(date.fromisoformat, (c["first"], c["last"]))
        self.dates = tuple((start+timedelta(days=i)).isoformat()
                           for i in range((stop-start).days+1))
        self.prime = union(pattern(600,840) << (i*SLOTS)
                           for i, d in enumerate(self.dates) if date.fromisoformat(d).weekday()<5)
        self.reasons, self.bits = {}, {}
        self.pending = defaultdict(list)
        assigned = defaultdict(list)
        for k, row in self.rows.items():
            room = row["room_id"]
            reason = classify(row)
            if room and room not in self.rooms:
                raise ValueError("Missing inventory match")
            if reason == "project":
                mask = project(profile, row)
                if mask:
                    self.bits[k] = mask
                    assigned[room].append(k)
                    reason = "projected"
                else:
                    reason = "no_teaching_dates"
            if reason in {"room_missing_dates", "room_missing_clock"}:
                self.pending[room].append(k)
            self.reasons[k] = reason

        self.fixed, self.crowded, self.ug, self.mixed = {}, {}, {}, {}
        self.bundles, self.by_room, self.overlap = {}, {}, []
        self.by_building = defaultdict(list)
        for room in sorted(self.rooms):
            keys = sorted(assigned[room])
            self.by_building[self.rooms[room]["building"]].append(room)
            mask = repeated = 0
            levels = defaultdict(int)
            for k in keys:
                repeated |= mask & self.bits[k]
                mask |= self.bits[k]
                levels[band(self.rows[k]["course"])] |= self.bits[k]
            self.fixed[room], self.crowded[room] = mask, repeated
            self.ug[room], self.mixed[room] = levels["ug"], levels["mixed"]
            bundles = list(group(room, keys, self.bits, self.rows))
            self.by_room[room] = sorted(b.key for b in bundles)
            for item in bundles:
                self.bundles[item.key] = item
                for a, b in combinations(item.claimants, 2):
                    shared = minutes(self.bits[a] & self.bits[b])
                    if shared:
                        tag = overlap_label(self.rows[a], self.rows[b], self.bits)
                        self.overlap.append((room,a,b,tag,shared))
            if sum(minutes(b.bits) for b in bundles) != minutes(mask):
                raise ValueError("Inconsistent block decomposition")
        self.inventory = self._inventory()

    def _inventory(self):
        counts = Counter(self.reasons.values())
        levels = []
        for level in LEVELS:
            raw = [k for k, x in self.rows.items() if band(x["course"]) == level]
            active = [k for k in raw if k in self.bits]
            levels.append(dict(level=level, rows=len(raw), projected=len(active),
                               rooms=len({self.rows[k]["room_id"] for k in active}),
                               sections=len({(self.rows[k]["course"],self.rows[k]["ref"]) for k in raw}),
                               candidates=len({self.rows[k]["course"] for k in raw}),
                               dates_unresolved=sum(self.reasons[k]=="room_missing_dates" for k in raw)))
        inventory = []
        for room in sorted(self.rooms):
            fixed = self.fixed[room]
            record = self.rooms[room]
            inventory.append(dict(room=room, building=record["building"], kind=record["kind"],
                                  capacity=record["capacity"], blocks=len(self.by_room[room]),
                                  pending=len(self.pending.get(room, ())),
                                  posted_min=minutes(fixed), prime_min=minutes(fixed & self.prime),
                                  duplicate_min=minutes(self.crowded[room]),
                                  ug_min=minutes(self.ug[room]), mixed_min=minutes(self.mixed[room])))
        group_stats = {}
        for column in ("kind","building"):
            idx = defaultdict(Counter)
            for line in inventory:
                bucket = idx[line[column]]
                bucket["rooms"] += 1
                for field in ("pending","posted_min","prime_min","duplicate_min","ug_min","mixed_min"):
                    bucket[field] += line[field]
            group_stats[column] = {k:dict(v) for k,v in sorted(idx.items())}
        dates = []
        for i, d in enumerate(self.dates):
            mask = DAY_MASK << (SLOTS*i)
            day = dict(date=d)
            for name, src in (("posted",self.fixed),("overlap",self.crowded),("ug",self.ug),
                              ("mixed",self.mixed)):
                day[name+"_min"] = sum(minutes(bits & mask) for bits in src.values())
            day["prime_min"] = sum(minutes(bits & mask & self.prime) for bits in self.fixed.values())
            dates.append(day)
        return dict(source=self.input_hash, reasons=dict(sorted(counts.items())), levels=levels,
                    rooms=inventory, aggregates=group_stats, dates=dates, blocks=len(self.bundles),
                    collision_pairs=dict(sorted(Counter(x[3] for x in self.overlap).items())),
                    simultaneous_pairs=digest(sorted(self.overlap)),
                    claim_min=sum(minutes(x) for x in self.bits.values()),
                    unique_min=sum(minutes(x) for x in self.fixed.values()),
                    overlap_min=sum(minutes(x) for x in self.crowded.values()),
                    undergraduate_min=sum(minutes(x) for x in self.ug.values()),
                    prime_min=sum(minutes(x & self.prime) for x in self.fixed.values()))
