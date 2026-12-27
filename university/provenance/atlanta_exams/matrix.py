"""Extract class patterns and exam times directly from the two known single-page matrices."""

from __future__ import annotations

from collections import defaultdict
from datetime import date
from pathlib import Path
import re

from ..relocations.review import digest, read, require
from ..atlanta_oscar.public import _clock

HERE = Path(__file__).resolve().parent
MATRIX = "504d49ee70e606f0667a2a7f6c8d48e7fd69a65161f164750dc34a05ba8649e0"
WEEKDAY = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
SPECIAL = {
    "ECE 3710 *online, MATH 1551": ("ECE 3710", "MATH 1551"),
    "PHYS 2211": ("PHYS 2211",),
    "PHYS 2212": ("PHYS 2212",),
    "MATH 1553/1554": ("MATH 1553", "MATH 1554"),
    "MATH 1552": ("MATH 1552",),
}


def _meeting_date(label):
    m = re.fullmatch(r"([A-Za-z]+), Dec(?:ember)? ([0-9]+)", label)
    require(m, "Review exam dates")
    day = date(2026, 12, int(m[2]))
    require(WEEKDAY[day.weekday()] == m[1][:3], "Calendar weekday mismatch")
    return str(day)


def _interval(label):
    start, end = label.split(" - ")
    a, b = _clock(start), _clock(end)
    require(a < b, "Negative duration")
    return f"{a}-{b}"


def _scan_half(spans, split, limit):
    # Use the published x coordinates for class days, start, end and exam cells.
    day_x, start_x, end_x, exam_x = split
    cols = [[] for _ in split]
    for x, y, color, label in spans:
        if not (day_x - 2 < x < exam_x + 2 and 110 < y < limit and color == 0):
            continue
        hits = [i for i, target in enumerate(split) if abs(target - x) < 1]
        require(len(hits) == 1, "Unexpected matrix column")
        cols[hits[0]].append((y, label))
    for column in cols:
        column.sort()
    require(len(cols[0]) == len(cols[1]) == len(cols[2]) > 0 and len(cols[3]) % 2 == 0,
            "Ragged matrix columns")
    groups = []
    for (y, label), (t, span) in zip(cols[3][::2], cols[3][1::2], strict=True):
        require(0 < t - y < 14, "Unpaired exam date and time")
        groups.append((y, _meeting_date(label) + " " + _interval(span)))
    used = set()
    for (y, days), (y1, start), (y2, end) in zip(*cols[:3], strict=True):
        require(re.fullmatch("[MTWRF]{1,5}", days) and max(y, y1, y2) - min(y, y1, y2) < 1,
                "Check row alignment")
        candidates = [(line, when) for line, when in groups if line <= y + 1]
        require(candidates, "No exam block above this row")
        line, slot = candidates[-1]
        used.add(line)
        yield [days + " " + _interval(start + " - " + end), slot]
    require(len(used) == len(groups), "Empty exam block")


def extract(spans, edition):
    require(edition in ("april", "september"), "Unsupported source")
    left, right, bottom = (
        ((21, 68, 134, 200), (316, 361, 427, 491), 735) if edition == "april"
        else ((21, 69, 139, 203), (318, 363, 429, 493), 720))
    ordinary = [*_scan_half(spans, left, bottom), *_scan_half(spans, right, 915)]
    labels = []
    dates = []
    intervals = []
    for x, y, color, label in spans:
        if color or not (x < 300 and bottom < y < 914):
            continue
        if abs(x - left[0]) < 1:
            labels.append((y, label))
        elif abs(x - left[2]) < 1:
            dates.append((y, label))
        elif abs(x - left[3]) < 1:
            intervals.append((y, label))
        else:
            raise ValueError("Check lower-left cells")
    common, reading, conflict = {}, [], []
    for (y, label), (y1, day), (y2, span) in zip(sorted(labels), sorted(dates), sorted(intervals), strict=True):
        require(max(y, y1, y2) - min(y, y1, y2) < 1, "Misaligned special date")
        slot = _meeting_date(day) + " " + _interval(span)
        if label in SPECIAL:
            for code in SPECIAL[label]:
                require(code not in common, "Duplicate common course")
                common[code] = slot
        elif label == "Reading Period":
            reading.append(slot)
        elif label == "Conflict Period":
            conflict.append(slot)
        else:
            raise ValueError("Unknown special period")
    require(set(common) == {k for group in SPECIAL.values() for k in group}, "Missing common course")
    return dict(regular=sorted(ordinary), common=common, reading=reading, conflict=conflict)


def grouped(data):
    result = defaultdict(list)
    for pattern, slot in data["regular"]:
        result[pattern].append(slot)
    return {k: sorted(values) for k, values in sorted(result.items())}


def compare(april, september):
    earlier, current = grouped(april), grouped(september)
    return dict(
        earlier_rows=len(april["regular"]), current_rows=len(september["regular"]),
        earlier_keys=len(earlier), current_keys=len(current),
        current_slots=len({v for k, v in september["regular"]}),
        ambiguous_earlier={k: v for k, v in earlier.items() if len(v) != 1},
        ambiguous_current={k: v for k, v in current.items() if len(v) != 1},
        changed={k: [earlier.get(k, []), current.get(k, [])]
                 for k in sorted(set(earlier) | set(current)) if earlier.get(k) != current.get(k)},
        special_equal=all(april[k] == september[k] for k in ("common", "reading", "conflict")),
    )


def load():
    data = read(HERE / "dates.json")
    require(digest(data) == MATRIX, "Exam period facts changed")
    return data


def reconstruct(data, edition):
    require(edition in {"april", "september"}, "Unknown matrix")
    regular = [[pattern, slot] for slot, patterns in data["class_patterns"].items() for pattern in patterns]
    if edition == "april":
        regular += data["april_additional"]
    out = dict(regular=sorted(regular), common=data["common"], reading=data["reading"], conflict=data["conflict"])
    require(digest(out) == data["source_versions"][edition]["normalized_digest"],
            "Exam rows differ from reviewed source")
    return out
