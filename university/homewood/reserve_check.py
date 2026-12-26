"""Replay local reserve proofs from dated records, without matching or solver dependencies."""
from collections import Counter

from ..campus.protocol import digest
from .reserve_grid import DESIGN
from .verify_restore import occupancy


def independent(actual, rooms, prior):
    usable = {r["room_id"] for r in rooms}
    damaged = {i for i, loc in enumerate(prior) if loc is not None and loc not in usable}
    blank = [None if i in damaged else value for i, value in enumerate(prior)]
    base, daily = occupancy(actual, rooms, blank, details=True)
    options = {}
    for i in damaged:
        item = actual[i]
        free = set()
        for r in rooms:
            key = r["room_id"]
            if r["capacity"] < item["amount"]:
                continue
            if not any(item["begin"] < end and begin < item["end"]
                       for day in item["dates"] for begin, end, _ in daily.get((key, day), ())):
                free.add(key)
        options[i] = free
    return base, options


def replay(actual, options, proof, allow):
    pressure = Counter()
    total = right = 0
    scale = DESIGN["denominator_precision"]
    for line in proof:
        ids, t = line["ids"], line["minute"]
        w = line["weight"]
        if (type(t) is not int or type(w) is not int or w <= 0 or not ids
            or any(type(i) is not int or i not in options for i in ids) or ids != sorted(set(ids))):
            raise ValueError("Invalid Hall set")
        for i in ids:
            x = actual[i]
            if not (line["day"] in x["dates"] and x["begin"] <= t < x["end"]):
                raise ValueError("Not a simultaneous set on this day")
            pressure[i] += w
        deficit = len(ids) - len(set().union(*(options[i] for i in ids)))
        if deficit < 1 or line["deficit"] != deficit:
            raise ValueError("Invalid Hall deficit")
        total += w
        right += w * deficit
    overcount = sum(p - min(p, scale) for p in pressure.values())
    numerator = right - overcount - scale * allow
    lower = 0 if total == 0 else max(0, -(-numerator // total))
    return dict(lower=lower, allowance=allow, cuts=len(proof), total_weights=total,
                weighted_deficit=right, overcount=overcount, unit=scale, hash=digest(proof))


def verify(actual, rooms, original, local, outputs, logs):
    if len(original) != len(actual) or len(local) != len(actual):
        raise ValueError("Roster changed")
    base, options = independent(actual, rooms, original)
    n = len(options)
    if not n or any(local[i] != original[i] for i in range(len(actual)) if i not in options):
        raise ValueError("Invalid frozen comparator")
    local_base = occupancy(actual, rooms, local)
    restored = sum(local[i] is not None for i in options)
    if local_base["missing"] != base["missing"] - restored:
        raise ValueError("Invalid local loss count")
    maximum = len({original[i] for i in options})
    if set(outputs) != {str(v) for v in DESIGN["recovery_pct"]} or set(outputs) != set(logs):
        raise ValueError("Incomplete coverage comparisons")
    records = {}
    for key, item in outputs.items():
        limit = (n * int(key) + 99)//100
        summary = replay(actual, options, item["proof"], n-limit)
        plan, sizes = item["plan"], item["required"]
        if len(plan) != len(actual) or any(plan[i] != v for i, v in enumerate(original) if i not in options):
            raise ValueError("Displaced an unrelated period")
        if not summary["lower"] <= len(sizes) <= maximum or any(
                type(x) is not int or not 0 < x <= DESIGN["additional_capacity"] for x in sizes):
            raise ValueError("Unsupported reserve count or capacity")
        extras = {f"hypothetical-reserve-{i:03d}": v for i, v in enumerate(sizes, 1)}
        used = []
        for k, value in extras.items():
            demand = [actual[i]["amount"] for i in options if plan[i] == k]
            if not demand or max(demand) != value:
                raise ValueError("Unused or misstated reserve room")
            used.extend(demand)
        available = rooms + [dict(room_id=k, capacity=v) for k, v in extras.items()]
        result = occupancy(actual, available, plan)
        recovered = sum(plan[i] is not None for i in options)
        if recovered < limit or base["missing"] != result["missing"] + recovered:
            raise ValueError("Changed denominator or recovery below target")
        trace = logs[key]
        tested = [x["extra"] for x in trace["tests"]]
        if (trace["lower"] != summary["lower"] or not tested or tested[-1] > maximum or
                tested != list(range(summary["lower"], tested[-1]+1)) or len(sizes) > tested[-1] or
                trace["tests"][-1]["attained"] != [len(sizes), n-recovered, len(used), sum(sizes)]):
            raise ValueError("Altered search or outcome")
        records[key] = dict(proof=summary, assigned=result, minimum_required=limit,
                            additional_rooms=len(sizes), attained_capacities=sizes,
                            exact=len(sizes) == summary["lower"], overflow_periods=len(used),
                            recovered=recovered, unsupported_affected=n-recovered)
    return dict(periods=len(actual), affected=n, lost_rooms=maximum,
                unchanged_placed=len(actual)-base["missing"], preexisting_missing=base["missing"]-n,
                local=local_base, directly_restored=restored,
                no_local_room=sum(not opts for opts in options.values()), targets=records)
