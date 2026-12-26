"""Exact, time-compressed enumeration on a restricted set of published USC components."""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from itertools import combinations
from math import prod

from ...verify import require
from ..dornsife_fall import screen
from ..viterbi26 import fall

DAYS = "MTWRFSU"
WINDOW = [9*60, 17*60]
DAY_MASK = (1 << 1440)-1
INSIDE = ((1 << (WINDOW[1]-WINDOW[0]))-1) << WINDOW[0]
EDGES = sum((DAY_MASK ^ INSIDE) << (n*1440) for n in range(7))
COST = ("max_day_span", "weekly_gap", "outside_window")
FRONTIER = "minimize_all_keep_equal"


@dataclass(frozen=True)
class Group:
    course: str
    representative: tuple[str, ...]
    busy: int
    padded: int
    size: int
    without_badge: int


def collapse(options, sections, gap):
    """Merge only choices with identical busy and padded masks within one course."""
    seen = set()
    values = defaultdict(list)
    for c in options:
        key = c.course, c.ids
        require(key not in seen, "duplicated course bundle")
        seen.add(key)
        selected = [sections[c.course][s] for s in c.ids]
        raw = [fall.mask(s) for s in selected]
        unpadded = sum(raw)
        require(unpadded.bit_count() == sum(x.bit_count() for x in raw), "bundle overlap")
        require(c.busy == sum(fall.mask(s, gap) for s in selected), "padded bundle drift")
        badge = any(s["clearance_icon"] for s in selected)
        values[c.course, unpadded, c.busy].append((badge, c.ids))
    for (code, bits, padded), paths in sorted(values.items()):
        yield Group(code, min(paths)[1], bits, padded, len(paths), sum(not flag for flag, _ in paths))


def costs(mask):
    """Half-open time slots. Padding excludes choices but does not increase instructional minutes."""
    total = mask.bit_count()
    edge = (mask & EDGES).bit_count()
    high, span = 0, 0
    while mask:
        day = mask & DAY_MASK
        if day:
            d = day.bit_length() - (day & -day).bit_length() + 1
            high, span = max(high, d), span+d
        mask >>= 1440
    return high, span-total, edge


def interval_cost(rows):
    """Independent interval verifier on selected, unpadded sections, including different days within a row."""
    days = defaultdict(list)
    edge, amount = 0, 0
    for row in rows:
        for block in row["intervals"]:
            a, b = (fall.minute(block[k]) for k in ("start", "end"))
            for d in block["days"]:
                days[d].append((a, b))
                amount += b-a
                edge += max(0, min(b, WINDOW[0])-a) + max(0, b-max(a, WINDOW[1]))
    spans, gaps = [], []
    for slots in days.values():
        slots.sort()
        for left, right in zip(slots, slots[1:]):
            require(left[1] <= right[0], "clock overlap in witness")
            gaps.append(right[0]-left[1])
        spans.append(slots[-1][1]-slots[0][0])
    require(sum(spans)-sum(gaps) == amount, "time identity")
    return max(spans), sum(gaps), edge


def dominates(a, b):
    return a != b and all(x <= y for x, y in zip(a, b))


def pareto(scores):
    """In sorted cost order a later vector cannot dominate an earlier one."""
    kept = []
    for key in sorted(scores):
        if not any(dominates(old, key) for old in kept):
            kept.append(key)
    return kept


def check_disjoint(layers):
    # The multiplicity shortcut is safe only after checking *every* potential code and ID across slots.
    for a, b in combinations(layers.values(), 2):
        require({x.course for x in a}.isdisjoint(x.course for x in b), "repeated course across slots")
        require({i for x in a for i in x.ids}.isdisjoint(i for x in b for i in x.ids), "repeated ID across slots")


def enumerate_times(layers, sections, gap):
    require(layers and all(layers.values()), "empty domain")
    check_disjoint(layers)
    ordered = sorted(layers, key=lambda key: (len(layers[key]), key))
    compressed = [list(collapse(layers[key], sections, gap)) for key in ordered]
    combinations_in_model = prod(map(len, compressed))
    require(combinations_in_model <= 4_000_000, "large domain, review enumeration budget")
    scores = Counter()
    clean = Counter()
    witness = {}
    stack = []

    def visit(j, padded, actual, weight, no_icon):
        if j == len(compressed):
            key = costs(actual)
            scores[key] += weight
            if key not in witness or (no_icon and not clean[key]):
                witness[key] = [[n, x.course, list(x.representative)] for n, x in sorted(zip(ordered, stack))]
            clean[key] += no_icon
            return
        for group in compressed[j]:
            if not (padded & group.padded):
                stack.append(group)
                visit(j+1, padded | group.padded, actual | group.busy, weight * group.size,
                      no_icon * group.without_badge)
                stack.pop()

    visit(0, 0, 0, 1, 1)
    return {"product": prod(map(len, layers.values())), "compressed_product": combinations_in_model,
            "without_overlap": sum(scores.values()), "without_overlap_or_badge": sum(clean.values()),
            "distinct_costs": len(scores),
            "frontier": [{"cost": list(k), "combinations": scores[k], "no_badge": clean[k],
                          "selection": witness[k]} for k in pareto(scores)],
            "bounds": [[min(k[i] for k in scores), max(k[i] for k in scores)] for i in range(3)] if scores else None}


def verify_result(point, groups, index, by_slot, gap):
    """Check membership, component set, credit and timing by intervals, independently of bitset arithmetic."""
    chosen = {slot: (code, ids) for slot, code, ids in point["selection"]}
    require(len(chosen) == len(point["selection"]), "duplicate witness slot")
    screen.verify_selection(chosen, groups, index, by_slot, gap)
    sections = [s for code, ids in chosen.values() for s in groups[code] if s["section"] in ids]
    require(tuple(point["cost"]) == interval_cost(sections), "objective drift")
    require((point["no_badge"] > 0) == (not any(s["clearance_icon"] for s in sections)), "badge counts")
