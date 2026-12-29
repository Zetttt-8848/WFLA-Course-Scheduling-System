"""Hall cuts for four shared HMA occurrences. No event ticket is granted here."""

from __future__ import annotations

from itertools import product

from ....policies import austin_events as p95, austin_cs312 as p89
from ...neuro_audit import evaluate, minute
from . import as_tuple, complies, require


def sessions():
    occasions = list(p95.series())
    require(len(occasions) == len({x["event"] for x in occasions}) == 4
            and all(x["available"] is x["allocation"] is None for x in occasions),
            "Unreviewed ticket conditions")
    return occasions


def admissible(begin, end, start, finish, gap):
    # No adjacent tests or events. The modeled margin is additional to the full printed interval.
    separation = max(start - end, begin - finish)
    return separation >= max(1, gap)


def exposure(audit, route):
    duty = [r for r in p95.requirements() if r["unique"] in route]
    if not duty:
        return None
    require(len(duty) == 1 and duty[0]["minimum"] == 1, "Compound signature-course duty")
    uid = duty[0]["unique"]
    if uid in p95.WEEKEND:
        return dict(mask=0, protected=0, conflict=0, weekend=True, outside_floor=None,
                    adjacent=0, overlap=0, eligible=0)
    changed = {r["unique"]: r for r in p95.overlay([audit.raw[k] for k in route])}
    # Removing the confirmed displaced student's meeting never releases a room or a place.
    omit = {}
    for row in p95.displaced():
        if row["unique"] in changed:
            raw = audit.raw[row["unique"]]["meetings"][row["index"]-1]
            require(row["date"] in raw["candidate_dates"], "Missing documented displacement")
            omit[row["unique"], row["date"]] = (minute(raw["start"]), minute(raw["end"]))
    used = {}
    for k in route:
        for d, items in audit.time[k].items():
            for segment in items:
                if segment[:2] == omit.get((k, d)):
                    continue
                used.setdefault(d, []).append(segment)
    old = as_tuple(audit.test_number_set(route))
    allowed = direct = collision = overlap = adjacent = eligible = 0
    edge = []
    for j, session in enumerate(sessions()):
        if session["event"] not in duty[0]["options"]:
            continue
        eligible |= 1 << j
        d = session["date"]
        s, e = minute(session["start"]), minute(session["end"])
        fixed = [(a, b) for a, b, *_ in used.get(d, ())]
        # Every path includes C S 312. Keep the first sitting even on a print-only identifier.
        fixed += [(minute(x["start"]), minute(x["end"])) for x in p89.exams() if x["date"] == d]
        if any(not admissible(a, b, s, e, audit.gap) for a, b in fixed):
            collision |= 1 << j
            if any(a < e and s < b for a, b in fixed):
                overlap |= 1 << j
            if any(a == e or b == s for a, b in fixed):
                adjacent |= 1 << j
            continue
        allowed |= 1 << j
        weekly = dict(used)
        weekly[d] = [*used.get(d, []), (s, e, session["building"], "unassigned")]
        after = as_tuple(evaluate(weekly, audit.gap))
        edge.append(after[3] - old[3])
        if complies(after, old):
            direct |= 1 << j
    return dict(mask=allowed, protected=direct, conflict=collision, weekend=False,
                outside_floor=min(edge, default=None), adjacent=adjacent, overlap=overlap, eligible=eligible)


def cut(counts, options):
    """Demand whose entire neighborhood lies in S must take tickets from S."""
    require(type(options) is int and options > 0 and all(
        type(k) is int and 0 <= k < 1 << options and type(n) is int and n > 0 for k, n in counts.items()),
        "Bad ticket masks")
    return [sum(n for mask, n in counts.items() if mask & ~s == 0) for s in range(1 << options)]


def matching(counts, options, quota):
    """External check uses the subset deficiency, separately from this augmenting-path routine."""
    require(type(quota) is int and quota >= 0, "Bad quota")
    demand = [k for k in sorted(counts) for _ in range(counts[k])]
    buckets = [[] for _ in range(options)]

    def seat(i, seen):
        for j in range(options):
            if j in seen or not demand[i] & (1 << j):
                continue
            seen.add(j)
            if len(buckets[j]) < quota:
                buckets[j].append(i)
                return True
            for t, other in enumerate(buckets[j]):
                if seat(other, seen):
                    buckets[j][t] = i
                    return True
        return False

    for i in range(len(demand)):
        seat(i, set())
    result = {k: [0] * options for k in sorted(counts)}
    for j, members in enumerate(buckets):
        for i in members:
            result[demand[i]][j] += 1
    return [[k, *row] for k, row in result.items()]


def trial(counts, options=4):
    required = cut(counts, options)
    obstruction = required[0]
    need = sum(counts.values())
    low = max(((n - obstruction + s.bit_count()-1)//s.bit_count()
               for s, n in enumerate(required) if s), default=0)
    levels = sorted({0, max(0, low-1), low})
    attempts = [dict(q=q, matrix=matching(counts, options, q)) for q in levels]
    result = dict(requested=need, no_window=obstruction, uniform=low if need and not obstruction else None,
                  trials=attempts, observed_allocation=None)
    validate(counts, result, options)
    return result


def validate(counts, result, options=4):
    """Verify every matching, each integer cut, and minimality without using the constructor."""
    n = sum(counts.values())
    blocked = counts.get(0, 0)
    bounds = {sum(group): sum(m for k, m in counts.items() if k | sum(group) == sum(group))
              for group in product(*[(0, 1 << i) for i in range(options)])}
    require(result["observed_allocation"] is None and n == result["requested"]
            and blocked == result["no_window"], "Admissions cannot be inferred")
    numbers = []
    matched = {}
    for attempt in result["trials"]:
        q = attempt["q"]
        require(type(q) is int and q >= 0, "Invalid scenario")
        numbers.append(q)
        matrix = attempt["matrix"]
        require([r[0] for r in matrix] == sorted(counts), "Missing event applicants")
        exposures = [0] * options
        for k, *row in matrix:
            require(len(row) == options and sum(row) <= counts[k], "Duplicate ticket claim")
            for j, total in enumerate(row):
                require(type(total) is int and total >= 0 and (total == 0 or k & (1 << j)),
                        "Event unreachable")
                exposures[j] += total
        failure = max(v - q * s.bit_count() for s, v in bounds.items())
        require(max(exposures) <= q and sum(exposures) == n - failure, "Matching or cut does not certify supply")
        matched[q] = n - failure
    require(numbers and numbers[0] == 0 and numbers == sorted(set(numbers)), "Lost event trial")
    top = numbers[-1]
    require(matched[top] == n - blocked and (not top or matched.get(top-1, n) < n - blocked)
            and numbers == sorted({0, top, max(0, top-1)}), "Missing tight boundary trial")
    require(result["uniform"] == (top if n and not blocked else None), "Overstated ticket threshold")
