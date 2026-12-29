"""Independent single-person support from dated projections. No search-engine imports."""

from __future__ import annotations

from collections import Counter
from functools import lru_cache
from itertools import chain, combinations

from ....policies import austin_bio_flex, austin_cs312, austin_events
from ...neuro_audit import collision, evaluate, minute
from . import KEYS, as_tuple, digest, require
from .rules import gate


def inspect_event(review, ids, recorded):
    """Audit the clock choices independently. In particular the Sep 30 CS hold covers every route."""
    demands = [item for item in austin_events.RULES if set(item[0]).intersection(ids)]
    if not demands:
        require(recorded is None, "Spurious new duty")
        return
    require(len(demands) == 1 and recorded is not None, "Missing signature duty")
    if set(austin_events.WEEKEND).intersection(ids):
        require(recorded["weekend"] and recorded["mask"] == 0, "Unresolved weekend")
        return
    records = [review.audit.raw[u] for u in ids]
    options = {screen["event"]: screen for screen in austin_events.screen(records)}
    pending = set()
    for u in ids:
        for row in austin_events.displaced():
            if u == row["unique"]:
                _, start, end = row["printed"]
                pending.add((u, row["date"], minute(start), minute(end)))
    meetings = []
    for u in ids:
        for day, spans in review.audit.time[u].items():
            for a, b, *_ in spans:
                if (u, day, a, b) not in pending:
                    meetings.append((day, a, b))
    meetings.extend((row["date"], minute(row["start"]), minute(row["end"]))
                    for row in austin_cs312.exams())
    active = good = overlap = adjacent = 0
    for i, slot in enumerate(austin_events.series()):
        if slot["event"] not in options:
            continue
        active |= 1 << i
        for day, a, b in meetings:
            if day != slot["date"]:
                continue
            x, y = minute(slot["start"]), minute(slot["end"])
            if min(y, b) > max(x, a):
                overlap |= 1 << i
            if x == b or a == y:
                adjacent |= 1 << i
        if all(day != slot["date"] or
               (b + max(1, review.audit.gap) <= minute(slot["start"]) or
                a - max(1, review.audit.gap) >= minute(slot["end"])) for day, a, b in meetings):
            good |= 1 << i
        # Every newly imposed evening event costs 60 min outside 09:00–17:00.
        # Explicitly displaced meetings are wholly inside that window.
        require(minute(slot["end"]) - minute(slot["start"]) == 60 and minute(slot["start"]) >= 1020
                and all(540 <= a < b <= 1020 for _, _, a, b in pending), "New evening evidence")
    require(recorded == dict(mask=good, protected=0, conflict=active ^ good, weekend=False,
                             outside_floor=60 if good else None, adjacent=adjacent, overlap=overlap,
                             eligible=active), "Event clock or added evening load differs")


def shares_final(a, b):
    return a and b and a[0] == b[0] and max(a[1], b[1]) < min(a[2], b[2])


def incompatible(calendar_a, calendar_b, gap):
    for left, right in zip(calendar_a, calendar_b, strict=True):
        for x in left:
            for y in right:
                if collision(x, y, gap) or (x[1]-x[0] >= 75 and y[1]-y[0] >= 75
                                            and max(x[0], y[0]) - min(x[1], y[1]) < 20):
                    return True
    return False


def independent(review, strict):
    """Enumerate distinct detailed clocks in a different order, using direct occurrence lists.

    Merge equivalent room alternatives for one student only. If two registrations have
    different CS pools or final exam obligations we keep both even for identical lectures.
    """
    audit = review.audit
    days = sorted({d for times in audit.time.values() for d in times})
    order = (2, 0, 3, 1, 4, 5)
    final = dict(audit.final)
    if strict:
        for uid, start in austin_bio_flex.HOME.items():
            d, a, b = austin_bio_flex.FINAL[start]
            final[uid] = (d, minute(a), minute(b))
    table = {}
    groups = {slot: {} for slot in order}
    for uid in sorted(audit.time):
        if strict and gate(audit, (uid,)):
            continue
        pattern = tuple(tuple((a, b, site) for a, b, site, _ in audit.time[uid].get(d, [])) for d in days)
        bucket = groups[audit.group[uid]]
        key = pattern, final.get(uid), review.pools.get(uid)
        if key not in bucket:
            bucket[key] = uid
            table[uid] = pattern
    layers = [tuple(groups[i].values()) for i in order]
    require(all(layers), "No complete menu for a slot")
    # Group dates by the exact sequence of starts, ends and buildings on EVERY flattened route.
    signatures = {}
    for j in range(len(days)):
        key = tuple(v[j] for v in table.values())
        signatures.setdefault(key, []).append(j)
    reps = tuple(js[0] for js in signatures.values())
    multiplicity = tuple(len(js) for js in signatures.values())
    spans = {u: tuple(table[u][j] for j in reps) for u in table}
    lengths = {u: tuple(sum(b-a for a, b, _ in xs) for xs in ts) for u, ts in spans.items()}
    prohibitions = {}
    volume = []
    for i, layer in enumerate(layers):
        totals = {}
        for j, u in enumerate(layer):
            totals[lengths[u]] = totals.get(lengths[u], 0) | (1 << j)
            # Discard close adjacent long meetings internal to a registration as well.
            if any((x[1]-x[0] >= 75 and y[1]-y[0] >= 75 and y[0]-x[1] < 20)
                   for meetings in spans[u] for x, y in combinations(meetings, 2)):
                totals[lengths[u]] ^= 1 << j
            masks = []
            for future in layers[i+1:]:
                prohibited = 0
                for k, v in enumerate(future):
                    if shares_final(final.get(u), final.get(v)) or incompatible(spans[u], spans[v], audit.gap):
                        prohibited |= 1 << k
                masks.append(prohibited)
            prohibitions[u] = masks
        volume.append(totals)

    @lru_cache(maxsize=4096)
    def legal(i, used):
        result = []
        for count, bits in volume[i].items():
            more = tuple(a+b for a, b in zip(used, count, strict=True))
            if max(more) <= review.floor:
                result.append((bits, more))
        return result

    @lru_cache(maxsize=16384)
    def day_value(events):
        if not events:
            return (0,)*len(KEYS)
        return as_tuple(evaluate({"occurrence": [(*meeting, "local") for meeting in events]}, audit.gap))

    frequencies = Counter()
    prefix = []
    path = []

    def walk(i, choices, used):
        for mask, after in legal(i, used):
            candidates = choices[0] & mask
            while candidates:
                top = candidates.bit_length()-1
                candidates ^= 1 << top
                u = layers[i][top]
                remaining = tuple(v & ~b for v, b in zip(choices[1:], prohibitions[u], strict=True))
                if 0 in remaining:
                    continue
                path.append(u)
                prefix.append(spans[u])
                if remaining:
                    walk(i+1, remaining, after)
                else:
                    result = [0]*len(KEYS)
                    for weight, items in zip(multiplicity, zip(*prefix, strict=True), strict=True):
                        one = day_value(tuple(sorted(chain.from_iterable(items))))
                        for j in (0, 1, 3, 4, 5, 7):
                            result[j] += weight * one[j]
                        result[2] = max(result[2], one[2])
                        result[6] = max(result[6], one[6])
                    require(result[6] == review.floor and result[7] == 0, "New primary bound discrepancy")
                    frequencies[review.pools[path[1]], tuple(result)] += 1
                path.pop()
                prefix.pop()

    walk(0, tuple((1 << len(l))-1 for l in layers), (0,)*len(reps))
    day_value.cache_clear()
    legal.cache_clear()
    return frequencies


def verify_support(review, prior, profile):
    cert = prior["cert"]["routes"]
    for key, strict in (("relaxed", False), ("restricted", True)):
        counts = independent(review, strict)
        require(digest(sorted(counts.items())) == profile[key + "_hash"], "Clock partition differs")
        require(profile[key + "_profiles"] == [
            sum(n for (p, _), n in counts.items() if p == i) for i in range(len(review.groups))],
            "Changed clock counts")
        for row in profile["support"]:
            old, first = [cert[j]["metrics"] for j in row["pair"]]
            caps = [old, [min(x, y) for x, y in zip(old, first, strict=True)]]
            masks = [sum(1 << p for p in range(len(review.groups))
                         if any(p == pool and not any(x > y for x, y in zip(values, bound, strict=True))
                                for pool, values in counts)) for bound in caps]
            require(masks == row[key], "Individual capacity support changed")
            if strict:
                path = tuple(review.names[u] for u in cert[row["pair"][0]]["keys"])
                inspect_event(review, path, row["event"])
