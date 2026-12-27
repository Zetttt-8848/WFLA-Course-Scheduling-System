"""Compute anonymous summary statistics. Keep any examination of the graph in memory only."""

from __future__ import annotations

from array import array
from collections import Counter
import csv
import hashlib
import io
from itertools import combinations
from math import comb

from ..relocations.review import require

SIZE = 2788834
CSV_SHA = "e6de6ac8e3104f3e9a5e0778681229f58c56fdf46ae80d52fcff92e7d35242c6"
CSV_URL = "https://osf.io/download/n8rew/"
FIELDS = ["stid", "crsid", "field6", "gradstudent"]
SIZE_BANDS = ((1, "1–19"), (20, "20–39"), (40, "40–99"), (100, "100–199"), (200, "200+"))
LOAD_BANDS = ((1, "1–3"), (4, "4–5"), (6, "6–7"), (8, "8+"))
PAIR_BANDS = ((1, "1"), (2, "2–4"), (5, "5–9"), (10, "10–19"), (20, "20–49"),
              (50, "50–99"), (100, "100+"))


def _bin(n, limits):
    require(type(n) is int and n > 0, "Expected positive counts")
    return next(label for minimum, label in reversed(limits) if n >= minimum)


def _read(rows):
    require(next(rows, None) == FIELDS, "Check public schema")
    students = {}
    courses = {}
    classes = []
    degree_flags = []
    fields = set()
    total = 0
    for row in rows:
        require(len(row) == len(FIELDS), "Unexpected row length")
        sid, cid, group, level = row
        require(sid.isascii() and sid.isdecimal() and cid.isascii() and cid.isdecimal()
                and 1 <= len(sid) <= 6 and 1 <= len(cid) <= 6
                and level in ("0", "1") and group.isascii() and group.isprintable()
                and 1 <= len(group) <= 50, "Unexpected input types")
        # Treat broad study categories as a schema check only. No field-to-person map.
        fields.add(group)
        require(len(fields) <= 6, "Unexpected study categories")
        idx = students.setdefault(sid, len(students))
        course = courses.setdefault(cid, len(courses))
        if idx == len(classes):
            classes.append(array("I"))
            degree_flags.append(level)
        require(degree_flags[idx] == level, "Conflicting level flag")
        require(course not in classes[idx], "Repeated student to class edge")
        classes[idx].append(course)
        total += 1
    require(classes and courses, "Empty graph")
    return classes, degree_flags, len(courses), len(fields), total


def _unique_pairs(baskets, m, chunk):
    """Project the incidence relation in bounded blocks. Each bit marks a different classmate."""
    require(type(chunk) is int and 1 <= chunk <= 4096, "Invalid projection width")
    directed = 0
    for first in range(0, len(baskets), chunk):
        group = [0] * m
        last = min(len(baskets), first + chunk)
        for i in range(first, last):
            member = 1 << (i - first)
            for c in baskets[i]:
                group[c] |= member
        for courses in baskets:
            shared = 0
            for c in courses:
                shared |= group[c]
            directed += shared.bit_count()
    # Everyone contributes their own bit in exactly one block.
    directed -= len(baskets)
    require(directed >= 0 and directed % 2 == 0, "Inconsistent undirected count")
    return directed // 2


def _projection(baskets, m, sizes, chunk):
    require(baskets and sum(sizes) == sum(map(len, baskets)), "Broken incidence totals")
    load = {label: {"people": 0, "registrations": 0, "pair_occurrences": 0} for _, label in LOAD_BANDS}
    weights = Counter()
    for classes in baskets:
        k = len(classes)
        slot = load[_bin(k, LOAD_BANDS)]
        slot["people"] += 1
        slot["registrations"] += k
        slot["pair_occurrences"] += comb(k, 2)
        for a, b in combinations(sorted(classes), 2):
            weights[a * m + b] += 1
    grouped = {label: {"unique_class_pairs": 0, "pair_occurrences": 0} for _, label in PAIR_BANDS}
    for w in weights.values():
        bucket = grouped[_bin(w, PAIR_BANDS)]
        bucket["unique_class_pairs"] += 1
        bucket["pair_occurrences"] += w
    co_pairs, weight = len(weights), sum(weights.values())
    # Diagnostic only. No edge is removed from any schedule or feasibility test.
    omission = {str(t): {"any_pair": 0, "every_pair": 0} for t in (2, 5, 10)}
    pair_holders = 0
    for classes in baskets:
        if len(classes) < 2:
            continue
        pair_holders += 1
        shared = [weights[a * m + b] for a, b in combinations(sorted(classes), 2)]
        minimum, maximum = min(shared), max(shared)
        for t, out in omission.items():
            out["any_pair"] += minimum < int(t)
            out["every_pair"] += maximum < int(t)
    del weights
    nclasses = sum(size > 0 for size in sizes)
    peers = _unique_pairs(baskets, m, chunk)
    peer_occurrences = sum(comb(k, 2) for k in sizes)
    return dict(people=len(baskets), classes=nclasses, registrations=sum(sizes), course_load=load,
                distinct_class_pairs=co_pairs, class_pair_occurrences=weight,
                class_pair_weights=grouped, unique_peer_pairs=peers, peer_pair_occurrences=peer_occurrences,
                excess_peer_occurrences=peer_occurrences - peers,
                people_with_pairs=pair_holders, below_weight=omission)


def _by_size(baskets, reference_sizes):
    """Group inactive-free classes by the chosen registration base, always count level-0 people."""
    labels = [s for _, s in SIZE_BANDS]
    buckets = {s: {"classes": 0, "registrations": 0, "people": 0, "at_least_two": 0} for s in labels}
    by_id = {}
    large_people = large_twice = large_registrations = 0
    for classes in baskets:
        attended = Counter()
        for c in classes:
            if c not in by_id:
                by_id[c] = _bin(reference_sizes[c], SIZE_BANDS)
                buckets[by_id[c]]["classes"] += 1
            attended[by_id[c]] += 1
        for label, count in attended.items():
            buckets[label]["registrations"] += count
            buckets[label]["people"] += 1
            buckets[label]["at_least_two"] += count >= 2
        nlarge = attended["100–199"] + attended["200+"]
        large_people += nlarge >= 1
        large_twice += nlarge >= 2
        large_registrations += nlarge
    return {"bands": buckets, "at_least_100": {"people": large_people, "at_least_two": large_twice,
                                               "registrations": large_registrations}}


def summarize(rows, chunk=2048):
    classes, flags, m, categories, total = _read(iter(rows))
    subset = [basket for basket, flag in zip(classes, flags) if flag == "0"]
    sizes = [0] * m
    ug = [0] * m
    for basket, flag in zip(classes, flags):
        for c in basket:
            sizes[c] += 1
            ug[c] += flag == "0"
    shared = [c for c in range(m) if 0 < ug[c] < sizes[c]]
    mixed = dict(classes=len(shared), registrations_level0=sum(ug[c] for c in shared),
                 registrations_other=sum(sizes[c] - ug[c] for c in shared))
    return dict(records=total, field_categories=categories, mixed=mixed,
                level0=_projection(subset, m, ug, chunk), all_levels=_projection(classes, m, sizes, chunk),
                level0_by_own_size=_by_size(subset, ug), level0_by_combined_size=_by_size(subset, sizes))


def _verify(raw):
    require(len(raw) == SIZE and hashlib.sha256(raw).hexdigest() == CSV_SHA, "Unexpected data revision")


def incidence(raw: bytes) -> tuple[list[array], list[str], int]:
    """In-memory graph for authorized aggregate experiments. Never serialize the returned arrays.

    The result contains course baskets with fresh dense zero-based labels, the matching
    list of string flags ('0' includes pre-baccalaureate continuing education), and the number
    of course nodes before filtering. No original labels or fields of study are returned.
    """
    _verify(raw)
    with io.TextIOWrapper(io.BytesIO(raw), encoding="utf-8-sig", newline="") as stream:
        baskets, flags, courses, categories, total = _read(csv.reader(stream, strict=True))
    require((len(baskets), flags.count("0"), courses, categories, total)
            == (22051, 14811, 6072, 6, 118314), "Archived graph scope changed")
    return baskets, flags, courses


def from_bytes(raw, chunk=2048):
    """Only parse the public archive revision whose checksum was confirmed at OSF."""
    _verify(raw)
    with io.TextIOWrapper(io.BytesIO(raw), encoding="utf-8-sig", newline="") as stream:
        return summarize(csv.reader(stream, strict=True), chunk)


def fetch_raw() -> bytes:
    """Read the fixed public source once. Never log or persist its contents."""
    from urllib.request import Request, urlopen

    req = Request(CSV_URL, headers={"User-Agent": "University timetable research aggregate replay/1.0"})
    with urlopen(req, timeout=40) as response:
        raw = response.read(SIZE + 1)
    _verify(raw)
    return raw
