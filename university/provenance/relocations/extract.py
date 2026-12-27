"""Optional local verification of the public university notices.

Read the three articles as data only. Ignore bylines, commentary and names.
No raw room, course or instructor rows are written to disk.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date, datetime, time
from html import unescape
from itertools import combinations
import re

from ...campus.protocol import digest
from .review import load, require

CLOCK = r"(?:1[0-2]|[1-9])(?::[0-5]\d)?"
TAGS = re.compile(r"<(p|li|h3|tr)\b[^>]*>(.*?)</\1\s*>", re.S | re.I)
CHECKS = {
    "davis_0623": "43814ef51443cc2db5964450e38855ef221831fe0c7c2f70ed87d0c730d75735",
    "cmu_0911": "4da820753769968eb55811607dd3ab478fdbe3efd5d02ae8a4d0db9658b8a8f3",
    "cmu_0912": "d49f67cf375ad1f8e8c7595f0fa57460e1e7f7dda125ddd0e473636fbc5b6b81",
}
DATES = {
    "davis_0623": ("June 23, 2008", "12:10 p.m."),
    "cmu_0911": ("1:24 PM, Monday, September 10, 2018", "Tuesday, September 11"),
    "cmu_0912": ("2:00 PM, Tuesday, September 11, 2018", "Wednesday, September 12"),
}


def clean(raw):
    return " ".join(unescape(re.sub(r"<[^>]*>", " ", raw)).split())


def minute(value, suffix):
    parts = value.split(":")
    require(re.fullmatch(CLOCK, value) and suffix in {"am", "pm"}, "Invalid local time")
    return (int(parts[0]) % 12 + 12 * int(suffix == "pm")) * 60 + (int(parts[1]) if len(parts) > 1 else 0)


def davis(html):
    result, origin, reading = [], None, False
    for tag, raw in TAGS.findall(html):
        body = clean(raw)
        if tag == "h3":
            if reading:
                break
            reading = body.startswith("12:10 p.m.") and "relocation" in body.lower()
            continue
        if not reading:
            continue
        if tag == "p":
            m = re.fullmatch(r"Courses? in Chem (\d+)", body)
            if m:
                origin = "Chem " + m[1]
        elif tag == "li":
            m = re.fullmatch(r"([A-Z]+ (\d{3})[A-Za-z]*(?:-\d{3})?), (" + CLOCK + r") ([ap])\.m\. to ("
                             + CLOCK + r") ([ap])\.m\., to ([A-Za-z0-9 ]+)", body)
            require(m and origin and 1 <= int(m[2]) < 200, "Unexpected Davis class or location")
            destination = m[7].split()
            if destination[0].isdigit():
                destination.reverse()
            require(len(destination) == 2 and destination[0].isalpha() and destination[1].isdigit(),
                    "Davis room format changed")
            result.append((m[1], minute(m[3], m[4] + "m"), minute(m[5], m[6] + "m"),
                           origin, " ".join(destination), "L" if int(m[2]) < 100 else "U"))
    return result, {"graduate_only_move": 0, "graduate_only_cancel": 0, "unchanged_exam": 0}


def cmu(html):
    result, excluded = [], {"graduate_only_move": 0, "graduate_only_cancel": 0, "unchanged_exam": 0}
    require("Baker Hall 136A" in clean(html), "Unknown source room")
    for tag, raw in TAGS.findall(html):
        if tag == "p":
            body = re.sub(r"\s*\([^)]*\)", "", clean(raw))
            if "canceled" in body and (match := re.search(r"(\d{5}/\d{5}) from", body)):
                require(all(int(code[2:]) >= 600 for code in match[1].split("/")),
                        "A cancellation may involve an undergraduate course")
                excluded["graduate_only_cancel"] += 1
            if "exam" in body and "previously scheduled" in body:
                excluded["unchanged_exam"] += 1
        if tag != "tr":
            continue
        cells = [re.sub(r"\s*\([^)]*\)", "", clean(c)).strip()
                 for c in re.findall(r"<td\b[^>]*>(.*?)</td>", raw, re.S | re.I)]
        if not cells or not re.match(r"^\d{5}", cells[0]):
            continue
        m = re.fullmatch(r"(\d{5}(?:/\d{5})*)(?: [A-Z])?(?: from)? (" + CLOCK
                         + r")(?: noon)? (?:to|-) (" + CLOCK + r") (AM|PM)", cells[0])
        require(m and len(cells) == 2 and " " in cells[1], "Unexpected CMU class")
        codes = m[1].split("/")
        undergrad = sum(int(code[2:]) < 600 for code in codes)
        if not undergrad:
            excluded["graduate_only_move"] += 1
            continue
        suffix = m[4].lower()
        result.append((m[1], minute(m[2], suffix), minute(m[3], suffix), "BH 136A",
                       cells[1], "S" if undergrad == len(codes) else "M"))
    return result, excluded


def histogram(items):
    return dict(Counter(str(x) for x in items))


def project(rows, notice, day):
    """Event sweep with half-open intervals and adjacent destination turnovers."""
    require(rows and len({r[0] for r in rows}) == len(rows), "Empty or repeated meeting")
    origins, targets, changes = defaultdict(list), defaultdict(list), Counter()
    publication = datetime.fromisoformat(notice)
    midnight = datetime.combine(date.fromisoformat(day), time())
    lead, boundaries = [], dict(past=0, same=0, future=0)
    for _, start, end, origin, destination, _ in rows:
        require(0 <= start < end <= 1440 and origin != destination, "Invalid move or time")
        origins[origin].append((start, end))
        targets[destination].append((start, end))
        changes[start] += 1
        changes[end] -= 1
        delta = (midnight - publication).total_seconds() / 60 + start
        require(delta.is_integer(), "Notice must be minute aligned")
        lead.append(int(delta))
        boundaries["past" if delta < 0 else "future" if delta > 0 else "same"] += 1
    require(not origins.keys() & targets.keys(), "Reused closed room")
    occupancy, active, prev = Counter(), 0, min(changes)
    for clock, change in sorted(changes.items()):
        if clock > prev:
            occupancy[str(active)] += clock - prev
        active += change
        prev = clock
    require(active == 0, "Unbalanced intervals")
    gaps = []
    for spans in targets.values():
        spans.sort()
        gaps.extend(right[0] - left[1] for left, right in zip(spans, spans[1:]))
    require(all(g >= 0 for g in gaps), "Destination overlap detected")
    conflicts = sum(a < d and c < b for parts in origins.values()
                    for (a, b), (c, d) in combinations(parts, 2))
    return dict(moves=len(rows), labels=histogram(r[5] for r in rows),
                duration_minutes=histogram(r[2] - r[1] for r in rows),
                concurrent_by_minute=dict(occupancy), from_room_use=histogram(map(len, origins.values())),
                to_room_use=histogram(map(len, targets.values())),
                to_buildings=len({k.split()[0] for k in targets}),
                gaps_minutes=histogram(gaps), origin_collisions=conflicts,
                notice_lead_min=min(lead), notice_boundaries=boundaries)


def verify(pages):
    days = load()["days"]
    require(set(pages) == set(days), "All three original pages are required")
    for name, day in days.items():
        raw = pages[name]
        require(isinstance(raw, bytes) and 0 < len(raw) <= 900000, "Invalid article size")
        html = raw.decode("utf8")
        text = clean(html)
        require(all(stamp in text for stamp in DATES[name]), "Bulletin dates changed")
        rows, excluded = (davis if name == "davis_0623" else cmu)(html)
        require(digest([rows, excluded]) == CHECKS[name], "Published meeting records changed")
        computed = project(rows, day["notice"], day["date"])
        require(excluded == day["excluded"] and all(day[k] == v for k, v in computed.items()),
                "Movement projection mismatch")
