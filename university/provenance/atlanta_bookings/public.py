"""Read only the public AV Rooms weekly summary. No booking details or personal calendars."""

from __future__ import annotations

from datetime import date, timedelta
from html import unescape
from pathlib import Path
import re

from ...policies.atlanta import inventory, metadata
from ..relocations.review import digest, read, require

HERE = Path(__file__).resolve().parent
DESIGN = "ea75030f5d735972adfc8d71757c8fb105c52bef9d10f201ce967b9c20bcd285"
DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
KINDS = ("Class", "EMS", "LibCal", "Outlook", "free")
MONTHS = {9: "September", 11: "November", 12: "December"}
BASE = "https://avservices.gatech.edu"


def spec():
    d = read(HERE / "design.json")
    require(digest(d) == DESIGN and digest(metadata()) == d["year_source"], "Revisit the selected periods")
    return d


def selected():
    d = spec()
    codes = sorted({r["building_code"] for r in inventory()})
    return [(date.fromisoformat(week), code) for week in d["weekly_windows"] for code in codes] + [
        (date.fromisoformat(d["pilot"]["week"]), d["pilot"]["building"])]


def url(week, code):
    require(re.fullmatch(r"[0-9]{3}[a-z]?", code) and week.weekday() == 0, "Invalid week or building")
    return BASE + f"/building/{code}/schedule/?view=week&date={week.isoformat()}"


def cache_name(week, code):
    return f"{week.isoformat()}-{code}.json"


def duration(token):
    m = re.fullmatch(r"(?:(\d{1,2}) h)?(?: ?(\d{1,2}) min)?", token)
    require(m and token and int(m[2] or 0) < 60, "Unexpected time format")
    return int(m[1] or 0) * 60 + int(m[2] or 0)


def allocation(description):
    if description == "free all day":
        return [0, 0, 0, 0, 1440]
    if description.lower() in {"not loaded", "data not loaded", "schedule not loaded"}:
        return None
    values = {}
    for item in description.split(", "):
        key, _, token = item.partition(" ")
        require(key in KINDS and key not in values, "Unknown or repeated source")
        values[key] = duration(token)
    require(sum(values.values()) == 1440, "Expected whole local day")
    return [values.get(k, 0) for k in KINDS]


def _text(s):
    return " ".join(unescape(re.sub(r"<[^>]*>", " ", s)).split())


def parse(html, week, code):
    """Keep the room, date and source durations only. Never recover event names."""
    if " has no AV Rooms." in html:
        require(f'name="date" value="{week.isoformat()}"' in html
                and 'name="view" value="week"' in html
                and re.search(r'id="scope-av"\s+value="av"\s+checked>', html)
                and f'/building/{code}/schedule/?view=week&amp;date={week.isoformat()}&amp;scope=all' in html
                and "schedule-room" not in html and "<caption>" not in html, "Ambiguous empty AV view")
        return {}
    require("AV Rooms" in html and "schedule-room" in html, "Check weekly view")
    captions = re.findall(r"<caption>([^<]+)</caption>", html)
    require(len(captions) == 1, "Review missing weekly caption")
    last = week + timedelta(days=6)
    span = f"{week.day} {MONTHS[week.month]} to {last.day} {MONTHS[last.month]}"
    caption = unescape(captions[0])
    m = re.search(re.escape(", " + span) + r", AV Rooms, rooms 1-(\d+) of (\d+)$", caption)
    require(m and m[1] == m[2] and len(m[1]) <= 4, "Review dates, scope or pagination")
    require(f'name="date" value="{week.isoformat()}"' in html, "Page is for another date")
    require("Days before today are shown as last refreshed." in html, "Historical interpretation changed")
    results = {}
    for row in re.findall(r"<tr\b[^>]*>(.*?)</tr>", html, flags=re.S):
        rooms = re.findall(r'<th scope="row" class="schedule-room">(.*?)</th>', row, re.S)
        if not rooms:
            continue
        key = _text(rooms[0])
        require(len(rooms) == 1 and re.fullmatch("[A-Z0-9-]{1,20}", key)
                and key not in results and f"/building/{code}/" in row, "Duplicate or invalid room")
        cells = re.findall(r'<td class="schedule-day-cell[^"]*">(.*?)</td>', row, re.S)
        require(len(cells) == 7, "Incomplete room-week")
        values = []
        for i, cell in enumerate(cells):
            day = week + timedelta(days=i)
            label = f"{DAYS[i]} {day.day} {MONTHS[day.month][:3]}: "
            spans = re.findall(r'<span class="visually-hidden">([^<]+)</span>', cell)
            require(len(spans) == 1 and spans[0].startswith(label), "Unexpected day label")
            entry = allocation(spans[0][len(label):])
            if entry is not None and entry[-1] != 1440:
                # The displayed total excludes free time.
                text = _text(cell.split("</span>", 1)[1])
                require(duration(text) == sum(entry[:-1]), "Totals and source bars disagree")
            values.append(entry)
        results[key] = values
    require(len(results) == int(m[1]), "Unexpected number of spaces")
    return results
