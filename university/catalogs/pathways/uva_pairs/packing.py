"""Exact term-local combination counts and independently replayable conditional packing bounds."""
from __future__ import annotations

from datetime import date
from functools import lru_cache
from math import prod

from ...verify import require


def minutes(s):
    return 60*int(s[:2])+int(s[3:])


def clock(block):
    first = date.fromisoformat(block["first"])
    last = date.fromisoformat(block["last"])
    require(first <= last, "negative date window")
    return (first.toordinal(), last.toordinal(), frozenset("MTWRFSU".index(d) for d in block["days"]),
            minutes(block["start"]), minutes(block["end"]))


def compatible(left, right, minimum):
    """All recurring and single-day pairs. Dates are inclusive, clock intervals half-open."""
    for a, b, days, x, y in left:
        for c, d, weekdays, u, v in right:
            if y+minimum <= u or v+minimum <= x:
                continue
            lo, hi = max(a, c), min(b, d)
            if lo > hi:
                continue
            # Jan 1 of year 1 is Monday in Python's proleptic Gregorian calendar.
            if any(lo+(i-(lo-1)) % 7 <= hi for i in days & weekdays):
                return False
    return True


def roles(courses):
    """Component bundles are declared scenario inputs, not inferred from every visible course row."""
    components = {
        "CHEM 1410": ["Lecture", "Workshop"],
        "CHEM 1411": ["Laboratory"],
        "CHEM 2410": ["Lecture", "Discussion"],
        "CHEM 2420": ["Lecture", "Discussion"],
        "CHEM 3410": ["Lecture", "Discussion"],
        "CHEM 2411": ["Lecture", "Laboratory"],
        "ENGR 1010": ["Studio"],
        "ENGR 1020": ["Studio"],
        "PHYS 1429": ["Laboratory"],
        "CS 1110": ["Lecture", "Laboratory"],
        "CHE 2215": ["Lecture", "Discussion"],
        "CHE 3398": ["Lecture", "Laboratory"],
        "CHE 4491": ["Lecture", "Laboratory"],
    }
    return [(course, component) for course in courses for component in components.get(course, ["Lecture"])]


def domains(roster, spec):
    rows = [r for r in roster if r["term"] == spec["term"] and r["capacity"] > 0
            and r["class_id"] not in spec.get("removed", [])]
    layers = []
    for course, component in roles(spec["courses"]):
        options = sorted((r for r in rows if (r["course"], r["component"]) == (course, component)),
                         key=lambda r: r["class_id"])
        require(all(r["combined_capacity"] is None for r in options), "unmodeled combined seats")
        require(len({r["units"] for r in options}) <= 1, "inconsistent units inside role")
        layers.append(options)
    require(len({r["class_id"] for layer in layers for r in layer}) == sum(map(len, layers)),
            "class reused in multiple roles")
    require(layers and isinstance(spec["break_minutes"], int) and spec["break_minutes"] >= 0, "bad break")
    require(spec["workshop"] in ("first_digit", "any", "not_applicable"), "workshop alternative")
    require((any(c in PAIRED for c in spec["courses"])) == (spec["workshop"] != "not_applicable"),
            "chemistry component not specified")
    return layers


PAIRED = {"CHEM 1410", "CHEM 2410", "CHEM 2420", "CHEM 3410"}


def check(workshop, left, right):
    if workshop == "first_digit" and left["course"] == right["course"] and left["course"] in PAIRED:
        return left["section"][0] == right["section"][0]
    return True


def bits(mask):
    while mask:
        bit = mask & -mask
        yield bit.bit_length()-1
        mask -= bit


def solve(roster, spec):
    layers = domains(roster, spec)
    role_names = roles(spec["courses"])
    require(all(layers), "missing component evidence must be reported separately")
    # Large layers at the end allow suffixes to be counted by simple popcount.
    order = sorted(range(len(layers)), key=lambda i: len(layers[i]))
    layers = [layers[i] for i in order]
    names = [" / ".join(role_names[i]) for i in order]
    slots = {r["class_id"]: tuple(map(clock, r["meetings"])) for layer in layers for r in layer}
    full = tuple((1 << len(layer))-1 for layer in layers)
    masks = {}
    for i, layer in enumerate(layers):
        for k, row in enumerate(layer):
            masks[i, k] = tuple(
                sum(1 << j for j, other in enumerate(future)
                    if check(spec["workshop"], row, other) and compatible(
                        slots[row["class_id"]], slots[other["class_id"]], spec["break_minutes"]))
                for future in layers[i+1:]
            )

    def step(allowed, k):
        return tuple(a & b for a, b in zip(allowed[1:], masks[len(layers)-len(allowed), k], strict=True))

    live = [0]*len(layers)

    @lru_cache(maxsize=32768)
    def ways(allowed):
        if not all(allowed):
            return 0
        i = len(layers)-len(allowed)
        if len(allowed) == 1:
            live[i] |= allowed[0]
            return allowed[0].bit_count()
        count = 0
        for k in bits(allowed[0]):
            child = ways(step(allowed, k))
            if child:
                live[i] |= 1 << k
                count += child
        return count

    count = ways(full)
    ways.cache_clear()
    cap = [[row["capacity"] for row in layer] for layer in layers]
    participating = [sum(cap[i][k] for k in bits(m)) for i, m in enumerate(live)]
    bound = min(participating)

    def first(allowed, rotation):
        if not allowed:
            return ()
        if not all(allowed):
            return None
        i = len(layers)-len(allowed)
        for k in sorted(bits(allowed[0]), key=lambda j: (-cap[i][j], (j-rotation) % len(layers[i]))):
            child = first(step(allowed, k), rotation)
            if child is not None:
                return (k,)+child
        return None

    def complete(allowed, path=()):
        if not allowed:
            yield path
        elif all(allowed):
            for k in bits(allowed[0]):
                yield from complete(step(allowed, k), path+(k,))

    # Only multiplicities of synthetic bundles are retained. No allocation spans two terms.
    packed = []
    total = 0
    for rotation in range(40):
        if total == bound:
            break
        active = list(live)
        cap = [[row["capacity"] for row in layer] for layer in layers]
        trial, score = [], 0
        while score < bound:
            indices = first(active, rotation if rotation < 20 else (rotation+len(trial)))
            if indices is None:
                break
            qty = min(cap[i][k] for i, k in enumerate(indices))
            if rotation >= 20:
                qty = min(qty, 5)
            ids = [layers[i][k]["class_id"] for i, k in enumerate(indices)]
            trial.append([qty, ids])
            for i, k in enumerate(indices):
                cap[i][k] -= qty
                if not cap[i][k]:
                    active[i] &= ~(1 << k)
            score += qty
        if score > total:
            total, packed = score, trial
    if total < bound and count <= 12000:
        # Try the least flexible class on a limiting layer first, then conserve alternatives.
        pivot = participating.index(bound)
        choices = list(complete(full))
        require(len(choices) == count, "combination count mismatch")
        for limit in (40, 10, 5, 1):
            trial, score = [], 0
            cap = [[row["capacity"] for row in layer] for layer in layers]
            while choices:
                degrees = [[0 for _ in layer] for layer in layers]
                for path in choices:
                    for i, k in enumerate(path):
                        degrees[i][k] += 1
                scarce = min((k for k in bits(live[pivot]) if degrees[pivot][k]),
                             key=lambda k: degrees[pivot][k] / cap[pivot][k])
                options = (p for p in choices if p[pivot] == scarce)
                indices = min(options, key=lambda p: sum(degrees[i][k] / cap[i][k] for i, k in enumerate(p)))
                qty = min(limit, *(cap[i][k] for i, k in enumerate(indices)))
                ids = [layers[i][k]["class_id"] for i, k in enumerate(indices)]
                trial.append([qty, ids])
                for i, k in enumerate(indices):
                    cap[i][k] -= qty
                score += qty
                choices = [p for p in choices if all(cap[i][k] for i, k in enumerate(p))]
            if score > total:
                total, packed = score, trial
            if total == bound:
                break
            choices = list(complete(full))
    return {"spec": spec, "roles": names, "sections_per_role": [len(x) for x in layers],
            "units": sum(x[0]["units"] for x in layers),
            "before_clock_and_pairing": prod(map(len, layers)), "clock_and_pairing_tuples": count,
            "participating_sections": [m.bit_count() for m in live],
            "participating_capacities": participating, "upper": bound, "packed": total,
            "closed_bound": bound == total, "allocation": packed}


def occupied_days(row):
    # Independent replay. Expand the printed date windows instead of using the interval intersection formula.
    days = {}
    for b in row["meetings"]:
        first, last = (date.fromisoformat(b[k]).toordinal() for k in ("first", "last"))
        for n in range(first, last+1):
            if "MTWRFSU"[date.fromordinal(n).weekday()] in b["days"]:
                days.setdefault(n, []).append((minutes(b["start"]), minutes(b["end"]), row["class_id"]))
    return days


def replay(roster, report):
    spec = report["spec"]
    cells = domains(roster, spec)
    layer = {" / ".join(k): {r["class_id"]: r for r in x}
             for k, x in zip(roles(spec["courses"]), cells, strict=True)}
    keys = report["roles"]
    require(len(keys) == len(layer) and set(keys) == layer.keys(), "role inventory")
    remaining = {r["class_id"]: r["capacity"] for cell in cells for r in cell}
    expanded = {r["class_id"]: occupied_days(r) for cell in cells for r in cell}
    total = 0
    for qty, ids in report["allocation"]:
        require(type(qty) is int and qty > 0 and len(ids) == len(keys), "bundle multiplicity or arity")
        agenda = {}
        chem = {}
        for key, cid in zip(keys, ids, strict=True):
            require(cid in layer[key] and remaining[cid] >= qty, "unknown or exhausted class")
            obj = layer[key][cid]
            remaining[cid] -= qty
            if obj["course"] in PAIRED:
                chem.setdefault(obj["course"], []).append(obj["section"][:1])
            for day, windows in expanded[cid].items():
                agenda.setdefault(day, []).extend(windows)
        if spec["workshop"] == "first_digit":
            require(chem and all(len(s) == 2 and len(set(s)) == 1 for s in chem.values()), "paired section mismatch")
        for entries in agenda.values():
            entries.sort()
            for (_, b, prev), (c, _, cur) in zip(entries, entries[1:]):
                require(c-b >= (spec["break_minutes"] if prev != cur else 0), "replay timetable collision")
        total += qty
    require(total == report["packed"] <= report["upper"], "capacity arithmetic")
    require((total == report["upper"]) == report["closed_bound"], "bound status")
    return total
