"""Separate booking summaries, printed timetable intervals and room service evidence."""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime, timedelta
import re

from ...policies.atlanta import inventory, meetings
from ..relocations.review import NONE, official
from .public import DESIGN, HERE, KINDS, cache_name, digest, read, require, selected, spec, url

FROZEN = "ad628e9d1bab0eec6a42ce647b46051652ca362fe6b2f189479815517e773fba"
DAYS = "MTWRFSU"
DURATION_KEYS = ("loaded", "free_all_day", "class_days", "booked_days", *KINDS)
SOURCE = "https://syllabus.gatech.edu"
CHECKS = {
    "95000": ("CG", SOURCE + "/sites/default/files/2026-08/syllabus_4.pdf#page=1"),
    "95001": ("CU", SOURCE + "/sites/default/files/2026-08/syllabus_3.pdf#page=1"),
}
INDEX = SOURCE + "/search-syllabi?order=title&page=0&sort=asc"
SCOPES = ("all_math", "ug_catalog", "literal_all_math")


def minute(hm):
    h, m = hm.split(":")
    require(0 <= int(h) < 24 and 0 <= int(m) < 60, "Invalid clock")
    return int(h) * 60 + int(m)


def union(segments):
    total = last = 0
    for a, b in sorted(segments):
        require(0 <= a < b <= 1440, "Invalid interval")
        total += max(0, b - max(a, last))
        last = max(last, b)
    return total


def inventory_index():
    by_code = defaultdict(dict)
    for r in inventory():
        by_code[r["building_code"]][r["room"]] = r["nominal_capacity"]
    return by_code


def fixed_rows(rooms):
    printed = list(meetings())
    require(CHECKS.keys() <= {r["ref"] for r in printed}, "Recheck course crosswalk")
    actual = []
    for r in printed:
        key, room = r["building_code"], r["room"]
        if r["clock_status"] != "fixed":
            continue
        literal = bool(r["room_id"])
        if r["ref"] in CHECKS:
            review_section, syllabus = CHECKS[r["ref"]]
            expected = ("MATH 4107", review_section, "TR", "14:00", "15:15", "041", "*202")
            require((r["course"], r["section"], r["days"], r["start"], r["end"], key, room) == expected
                    and not literal and rooms[key]["202"] == 36
                    and official(r["school_id"], syllabus.split("#")[0]), "Recheck 4107 before using its clock")
            room = "202"
        elif not literal:
            continue
        require(room in rooms[key] and set(r["days"]) <= set(DAYS), "Missing classroom or weekday")
        actual.append(dict(building=key, room=room, ug=bool(r["ug_catalog_listed"]), literal=literal,
                           ref=r["ref"], days=r["days"], start=r["start"], end=r["end"]))
    clocks = Counter(f'{r["days"]} {r["start"]}-{r["end"]}' for r in actual)
    return actual, dict(
        department_rows=len(printed), fixed=sum(r["clock_status"] == "fixed" for r in printed),
        catalog_rows=sum(bool(r["ug_catalog_listed"]) for r in printed),
        literal=sum(r["literal"] for r in actual), reviewed=len(actual),
        catalog_reviewed=sum(r["ug"] for r in actual), clocks=dict(sorted(clocks.items())))


def timeline(records, code, day, mode):
    require(mode in SCOPES, "Unexpected comparison")
    raw = defaultdict(list)
    for r in records:
        if r["building"] != code or DAYS[day.weekday()] not in r["days"]:
            continue
        if (mode == "ug_catalog" and not r["ug"]) or (mode == "literal_all_math" and not r["literal"]):
            continue
        raw[r["room"]].append((minute(r["start"]), minute(r["end"])))
    return {room: union(intervals) for room, intervals in raw.items()}


def display(values):
    known = [v for v in values if v is not None]
    for v in known:
        require(type(v) is list and len(v) == len(KINDS) and all(type(k) is int and k >= 0 for k in v)
                and sum(v) == 1440, "Invalid local-day source durations")
    free = sum(v[-1] == 1440 for v in known)
    return [len(known), free, sum(v[0] > 0 for v in known), len(known) - free,
            *(sum(v[i] for v in known) for i in range(len(KINDS)))]


def compare(expected, values):
    """Necessary duration screens only. This page has no interval boundaries."""
    counts = Counter()
    for room, printed in expected.items():
        x = values.get(room)
        label = ("unknown" if x is None else
                 "short" if x[0] < printed else "long_enough")
        counts[label] += 1
        counts[label + "_printed"] += printed
        if x is not None:
            counts["class_deficit"] += max(0, printed - x[0])
            counts["any_deficit"] += max(0, printed - (1440 - x[-1]))
    return counts


def summarize(folder):
    rooms = inventory_index()
    rows, _ = fixed_rows(rooms)
    days = set(spec()["comparison_days"])
    summaries = []
    for week, code in selected():
        rec = read(folder.resolve() / cache_name(week, code))
        data = rec["minutes"]
        require(set(rec) == {"url", "checked", "response_sha256", "digest", "minutes"}
                and rec["url"] == url(week, code) and rec["digest"] == digest(data)
                and all(re.fullmatch(r"[A-Z0-9-]{1,20}", key) and len(v) == 7 for key, v in data.items()),
                "Unexpected room-week source")
        matching = data.keys() & rooms[code].keys()
        labels = []
        comparison = {}
        for i in range(7):
            day = week + timedelta(days=i)
            values = {room: v[i] for room, v in data.items()}
            labels.append(display(values.values()))
            if day.isoformat() in days:
                for scope in SCOPES:
                    detail = compare(timeline(rows, code, day, scope), values)
                    if detail:
                        comparison.setdefault(day.isoformat(), {})[scope] = dict(detail)
        summaries.append(dict(week=str(week), code=code, observed=len(data), matched=len(matching),
                              checked=rec["checked"], response_sha256=rec["response_sha256"],
                              digest=rec["digest"], url=rec["url"], daily=labels, comparisons=comparison))
    return {"schema": "gt_av_source_totals_v1", "design": DESIGN, "daily_fields": list(DURATION_KEYS),
            "buildings": summaries}


def structural(data):
    """Redownloads may differ in timestamps and HTML tokens. Keep all normalized values and digests."""
    return {**data, "buildings": [{k: v for k, v in r.items() if k not in ("checked", "response_sha256")}
                                   for r in data["buildings"]]}


def _valid_count(v):
    return type(v) is int and v >= 0


def check_day(row, size):
    require(len(row) == len(DURATION_KEYS) and all(_valid_count(v) for v in row),
            "Invalid day summary")
    loaded, free, school, booked, *minutes = row
    require(free + booked == loaded <= size and school <= booked
            and sum(minutes) == loaded * 1440 and school <= minutes[0] <= 1440 * school
            and free * 1440 <= minutes[-1] <= 1440 * loaded - booked, "Inconsistent room-day totals")


def check_gap(gap, expected, row):
    require(all(_valid_count(v) for v in gap.values()), "Invalid comparison count")
    keys = ("short", "long_enough", "unknown")
    groups = {k for k in keys} | {k + "_printed" for k in keys}
    require(set(gap) <= groups | {"class_deficit", "any_deficit"}, "Unknown comparison field")
    g = Counter(gap)
    require(sum(g[k] for k in keys) == len(expected)
            and sum(g[k + "_printed"] for k in keys) == sum(expected.values()),
            "MATH interval union differs from the frozen timetable")
    for k in keys:
        n, minutes = g[k], g[k + "_printed"]
        require(n <= minutes <= 1440 * n, "Invalid duration group")
    require(g["long_enough"] <= row[2] and g["long_enough"] + g["short"] <= row[0]
            and g["any_deficit"] <= g["class_deficit"] <= g["short_printed"]
            and g["short"] <= g["class_deficit"] and g["long_enough_printed"] <= row[4]
            and g["short_printed"] + g["long_enough_printed"] - g["class_deficit"] <= row[4],
            "Mismatch between course-clock totals and booking totals")


def _plain(counter):
    return dict(sorted(counter.items()))


def validate(data):
    d = spec()
    rooms = inventory_index()
    records, meeting_facts = fixed_rows(rooms)
    require(data["schema"] == "gt_av_source_totals_v1" and data["design"] == DESIGN
            and data["daily_fields"] == list(DURATION_KEYS), "Unknown summary schema")
    pairs = selected()
    require(len(pairs) == len(data["buildings"]), "Missing or extra weekly display")
    totals = defaultdict(Counter)
    daily = defaultdict(Counter)
    comparisons = defaultdict(lambda: defaultdict(Counter))
    empty = defaultdict(list)
    for (week, code), item in zip(pairs, data["buildings"], strict=True):
        key = str(week)
        lookup = datetime.fromisoformat(item["checked"])
        n, m = item["observed"], item["matched"]
        require(item["week"] == key and item["code"] == code and item["url"] == url(week, code)
                and lookup.utcoffset() == timedelta(0) and lookup.date() > week + timedelta(days=6)
                and all(re.fullmatch("[a-f0-9]{64}", item[k]) for k in ("digest", "response_sha256"))
                and _valid_count(m) and _valid_count(n) and m <= min(n, len(rooms[code]))
                and len(item["daily"]) == 7, "Wrong date, scope, room count or source")
        stats = totals[key]
        stats.update(buildings=1, inventory=len(rooms[code]), observed=n, matched=m,
                     missing=len(rooms[code]) - m, extra=n - m)
        if n == 0:
            empty[key].append(code)
        dates = set()
        for i, row in enumerate(item["daily"]):
            day = week + timedelta(days=i)
            check_day(row, n)
            by_day = dict(zip(DURATION_KEYS, row, strict=True))
            by_day.update(room_days=n, unknown=n - row[0])
            stats.update(by_day)
            daily[str(day)].update(by_day)
            if str(day) not in d["comparison_days"]:
                continue
            for scope in SCOPES:
                expected = timeline(records, code, day, scope)
                gap = item["comparisons"].get(str(day), {}).get(scope, {})
                check_gap(gap, expected, row)
                comparisons[scope][str(day)].update(gap)
                if expected:
                    dates.add(str(day))
        require(dates == set(item["comparisons"]) and
                all(set(x) <= set(SCOPES) for x in item["comparisons"].values()), "Comparison date out of scope")
    require(all(set(rows) == set(d["comparison_days"]) for rows in comparisons.values()),
            "Missing comparison dates")
    timestamps = [r["checked"] for r in data["buildings"]]
    return dict(start_utc=min(timestamps), end_utc=max(timestamps), math=meeting_facts,
                scope=d, empty=dict(empty), totals={k: _plain(v) for k, v in totals.items()},
                daily={k: _plain(v) for k, v in sorted(daily.items())},
                comparisons={k: {t: _plain(v) for t, v in dates.items()} for k, dates in comparisons.items()})


def load():
    data = read(HERE / "summary.json")
    require(digest(data) == FROZEN, "Frozen AV week summaries changed")
    return data


def build(folder=None):
    data = load()
    if folder is not None:
        replay = summarize(folder)
        require(structural(data) == structural(replay), "Weekly display drift. Keep the original snapshot.")
    return dict(schema="gt_av_building_review_v1", source_digest=FROZEN, **validate(data),
                evidence_type="real_partial", status="reference_only", holdout_eligible=False,
                room_service_verified=None, booking_intervals_verified=None, **NONE)


def progress_rows():
    x = build()
    d = x["scope"]
    weeks = {k: {f: x["totals"][k][f] for f in ("buildings", "observed", "matched", "unknown",
                                                 "free_all_day", "class_days")}
             for k in d["weekly_windows"]}
    yield dict(school_id=d["school_id"], term=d["term"], scenario_id="av_week_duration_review",
               run_id=x["schema"], coverage={"weekly_displays": weeks, "published_clocks": x["math"]["reviewed"],
                                              "verified_service": None},
               blocker="historical_display_is_not_evidence_of_bookability",
               evidence_type=x["evidence_type"], status=x["status"], **NONE,
               artifact_path="university/provenance/atlanta_bookings/README.md")
