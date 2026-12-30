"""Trace all old placements against source categories. Recheck overlaps two different ways."""

from collections import Counter
from itertools import combinations
from pathlib import Path
import csv
import re

from ..events import release
from ..exam_audit import audit as exams
from ..study import INPUT
from . import ARCHIVE, MISSING, ORDER, VERSION, cs, digest, read, require
from .catalog import INDEX, LECTURES, TITLES, WEB

FINGERPRINT = "a5cacdb0061f5172c19a2d5466bc1fa10eac554a50670ecc6ced2f364cbe7036"


def index(info):
    items = info["sources"]
    require(info["study"] == VERSION and info["term"] == "2026-fall" and info["pass_95"] is None
            and info["projections"] == INPUT and items.keys() == INDEX.keys(), "Changed scope")
    slots = {}
    for key, source in items.items():
        kind = "missing" if key == MISSING else "web" if key in WEB else "pdf"
        require(kind == source["source_type"] and source["slots"] and
                source["last_update"] == (WEB[key][0] if key in WEB else None), "Changed source type")
        if kind == "pdf":
            require(re.fullmatch("[a-f0-9]{64}", source["sha256"])
                    and source["pages"] >= max(INDEX[key][1]), "Invalid file metadata")
        else:
            require(source["sha256"] is None and source["pages"] is None, "Unsupported PDF claim")
        for j in source["slots"]:
            require(type(j) is int and 0 <= j < 703 and j not in slots, "Duplicate or invalid ordinal")
            slots[j] = key
    require(len(slots) == 42 and items[MISSING]["slots"] == [142], "Selection coverage changed")
    return slots


def load(path=ARCHIVE):
    info = read(path)
    require(digest(info) == FINGERPRINT, "Source mismatch")
    index(info)
    return info


def minutes(clock):
    h, m = map(int, clock.split(":"))
    require(0 <= h <= 23 and 0 <= m < 60, "Bad local time")
    return h*60+m


def overlaps(events):
    """Minutes of overlap per pair. The second implementation marks each occupied minute."""
    direct, marked = 0, 0
    for i, left in enumerate(events):
        for right in events[i+1:]:
            if left["date"] == right["date"]:
                direct += max(0, min(minutes(left["end"]), minutes(right["end"])) -
                              max(minutes(left["start"]), minutes(right["start"])))
    ticks = []
    for event in events:
        a, b = map(minutes, (event["start"], event["end"]))
        require(a < b, "No duration")
        ticks.append({(event["date"], j) for j in range(a, b)})
    for left, right in combinations(ticks, 2):
        marked += len(left & right)
    require(marked == direct, "Minute-set check failed")
    return direct


def schedule(keys, slots, known, optional):
    sequence = [slots[u] for u in keys]
    require(len(set(keys)) == 6 and all(INDEX[k][0] in expected
            for k, expected in zip(sequence, ORDER, strict=True)), "Unexpected subjects")
    events = [known[u][1] for u in keys if u in known]
    for k, u in zip(sequence, keys, strict=True):
        require((u in known) == (INDEX[k][2] == "interval"), "Clock coverage changed")
        if u in known:
            fact = known[u][1]
            require(fact["course"] == INDEX[k][0], "Wrong final course")
    kinds = Counter(INDEX[k][2] for k in sequence)
    lectures = Counter(INDEX[k][3] for k in sequence if INDEX[k][3] is not None)
    require(sum(lectures.values()) == 1 and set(lectures).issubset(LECTURES), "Missing seminar review")
    base = overlaps(events)
    risk = overlaps(events + [optional]) - base
    require(base == 0 and risk == 60*int("17375055" in sequence), "Review changed overlaps")
    same = [(a, b) for a, b in combinations(events, 2) if a["date"] == b["date"]]
    require(len(same) <= 1, "Review additional same-day exams")
    if same:
        early, late = sorted(same[0], key=lambda x: x["start"])
        require((early["course"], late["course"], early["date"]) == ("M 408C", "BIO 311C", "2026-12-12")
                and minutes(late["start"]) - minutes(early["end"]) == 30
                and minutes(late["end"]) - minutes(early["start"]) == 270,
                "Review same-day assessment load")
    primary, = [e for e in events if e["course"] == "C S 312"]
    maybe = kinds["tentative"] > 0 and primary["date"] in {"2026-12-10", "2026-12-11"}
    metrics = dict(clock_count=len(events), primary_pair_minutes=base, retake_pair_minutes=risk,
                   retake_clash=int(risk > 0), cs_primary_vs_tentative_bio=int(maybe), same_day_bio_calc=len(same))
    return metrics, kinds, lectures


def inspect(info):
    require(digest(info) == FINGERPRINT, "Use reviewed source metadata")
    slots = index(info)
    _, known = exams.indices(exams.load())
    optional, = (e for e in cs.exams(include_retakes=True) if e["optional_retake"] and e["exam"] == 3)
    measured = set()
    by_section = Counter()
    totals = Counter()
    grid = []
    labels = set()
    for panel in release.load():
        edition, phase, gap = panel["key"]
        courses = panel["cert"]["routes"]
        exams.check_intervals(courses, known)
        for cell in panel["cells"]:
            n, q = cell["N"], cell["q"]
            require((*panel["key"], n, q) not in labels, "Repeated cell")
            labels.add((*panel["key"], n, q))
            chosen = cell["stages"]["residual"]["witness"]
            count = Counter(dict.fromkeys([
                "served", "primary_pair_minutes", "retake_pair_minutes", "retake_clash",
                "cs_primary_vs_tentative_bio", "same_day_bio_calc", *TITLES, *LECTURES,
                *(f"clocks_{i}" for i in range(7))], 0))
            for m, j in chosen["blocks"]:
                if j is None:
                    continue
                keys = courses[j]["keys"]
                measured.update(keys)
                values, kinds, lectures = schedule(keys, slots, known, optional)
                count["served"] += m
                count["clocks_" + str(values.pop("clock_count"))] += m
                for v in (values, kinds, lectures):
                    for name, value in v.items():
                        count[name] += m*value
                for token in keys:
                    by_section[token] += m
            k = chosen["K"]
            require(n == sum(m for m, _ in chosen["blocks"]) and k == count["served"] and
                    sum(count[label] for label in TITLES) == 6*k and sum(count[label] for label in LECTURES) == k,
                    "Demand, placement or event denominator changed")
            totals.update(count)
            totals.update(demand=n, cases=1, retake_cases=int(count["retake_clash"] > 0))
            grid.append(dict(edition=edition, rotation=phase, extra_transfer_minutes=gap, q=q, N=n,
                             evidence_type="public_simulation", pass_95=None, unserved=n-k, **count))
    require(measured == slots.keys() and len(labels) == 216, "Missing selected registration or condition")
    return dict(grid=grid, totals=totals, usages=by_section)


def export(file, records):
    with Path(file).open("x", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, list(records[0]))
        writer.writeheader()
        writer.writerows(records)
