"""Independent counts from interval conflicts and allowed-index set intersections, without minute masks."""
from __future__ import annotations

import argparse
from collections import defaultdict
from dataclasses import dataclass
from functools import lru_cache
from itertools import combinations, product
from math import prod
from pathlib import Path

from ....policies import usc
from ...model import digest, packed, read_json, write_json
from ...verify import require
from ..westwood.proof import seal
from . import records

CERTIFICATE = records.RELEASE / "audit.json"
SEAL = "3ba61eef5a12da0dee516eb7ee66824cff546b3787485b1a42be227ec82792e9"


@dataclass(frozen=True)
class Choice:
    course: str
    sections: tuple[str, ...]
    intervals: tuple[tuple[str, int, int], ...]
    clearance: bool


def _minute(time):
    return int(time[:2])*60 + int(time[-2:])


def _times(row):
    return tuple((d, _minute(s["start"]), _minute(s["end"])) for s in row["intervals"] for d in s["days"])


def clash(a, b, gap):
    return any(d == e and x+gap > y and z+gap > w for d, w, x in a for e, y, z in b)


def pool(code, rows, units, gap):
    components = defaultdict(list)
    if any(t["identity_conflict"] for t in rows) or len({r["section"] for r in rows}) != len(rows):
        return
    for row in rows:
        components[row["component"]].append(row)
    if not ("Lecture" in components and set(components) <= {"Lecture", "Discussion", "Lab", "Quiz"}):
        return
    if any(r["units_max"] != 0 for r in rows if r["component"] != "Lecture"):
        return
    for choice in product(*components.values()):
        if any(not s["fixed"] or not s["intervals"] for s in choice):
            continue
        lec, = [x for x in choice if x["component"] == "Lecture"]
        if None in {lec["units_min"], lec["units_max"]} or not (lec["units_min"] <= units <= lec["units_max"]):
            continue
        intervals = [_times(x) for x in choice]
        if any(clash(a, b, gap) for a, b in combinations(intervals, 2)):
            continue
        yield Choice(code, tuple(sorted(x["section"] for x in choice)),
                     tuple(slot for group in intervals for slot in group), any(x["clearance_icon"] for x in choice))


def count(layers, gap):
    """Count all compatible choices and the subset with no clearance markers."""
    paths = sorted(layers, key=len)
    require(paths and all(paths), "empty candidate layer")
    n = len(paths)
    ids = [frozenset(range(len(row))) for row in paths]
    unmarked = frozenset(i for i, opt in enumerate(paths[-1]) if not opt.clearance)
    edges = {}
    for i, j in combinations(range(n), 2):
        for a, left in enumerate(paths[i]):
            edges[i, j, a] = frozenset(b for b, right in enumerate(paths[j])
                                       if left.course != right.course and set(left.sections).isdisjoint(right.sections)
                                       and not clash(left.intervals, right.intervals, gap))

    def recurse(depth, active, clear):
        if depth == n-1:
            return len(active[0]), len(active[0] & unmarked) if clear else 0
        total, clean = 0, 0
        for i in active[0]:
            rest = [current & edges[depth, j, i] for j, current in enumerate(active[1:], depth+1)]
            if all(rest):
                x, y = recurse(depth+1, rest, clear and not paths[depth][i].clearance)
                total += x
                clean += y
        return total, clean

    return recurse(0, ids, True)


def _accounting(groups):
    a, b = "ACCT 456", "ACCT 451"
    case, = [r for r in records.inputs() if r["id"] == "marshall-4-1-y3"]
    rows = [r for r in case["accepted"] if r["labels"] in ([a], [b])]
    require(len(rows) == 2 and all(r["units"] == [4] for r in rows), "accounting chart changed")
    evidence = []
    for code, kind in ((a, "Discussion"), (b, "Lab")):
        for entry in groups[code]:
            if entry["component"] == kind:
                evidence.append({k: entry[k] for k in ("section", "course", "component", "intervals", "source", "retrieved")})
    thresholds = {}
    for gap in (0, 10, 11, 15):
        axes = [list(pool(c, groups[c], 4, gap)) for c in (a, b)]
        thresholds[str(gap)] = {"options": list(map(len, axes)), "nonoverlap": count(axes, gap)[0]}
    return {"chart": case["url"], "year": case["year"], "column": case["column"], "slots": [r["slot"] for r in rows],
            "clocks": evidence, "partial_pair_only": True, "cases": thresholds}


def recompute(folder=records.RELEASE):
    selected = list(records.inputs())
    labels = set(records.ALTERNATES.values()) | {c for case in selected for item in case["accepted"] for c in item["labels"]}
    groups = defaultdict(list)
    for row in usc.sections("campus"):
        if row["course"] in labels:
            groups[row["course"]].append(row)
    expected = {(v["id"], v["mode"], v["gap"]): v for v in records.cases(folder)}

    @lru_cache(maxsize=300)
    def choices(course, units, gap):
        return tuple(pool(course, groups[course], units, gap))

    results = []
    for case in selected:
        for mode, gap, slots in records.scenarios(case):
            ref = expected[case["id"], mode, gap]
            domains = [[v for code in row["labels"] for v in choices(code, row["units"][0], gap)]
                       for row in slots.values()]
            require(ref["sizes"] == [[k, len(layer)] for k, layer in zip(slots, domains)], "option count mismatch")
            if not domains or not all(domains):
                require(ref["trial"] is None, "empty layer salvaged")
                results.append([case["id"], mode, gap, None])
                continue
            all_count, clean_count = count(domains, gap)
            stats = ref["trial"]
            require(stats["product"] == prod(map(len, domains)) and stats["without_overlap"] == all_count
                    and stats["without_overlap_or_badge"] == clean_count, "set-intersection count mismatch")
            results.append([case["id"], mode, gap, all_count, clean_count])
    require(len(results) == len(expected), "denominator mismatch")
    return {"version": records.VERSION, "case_manifest": records.SEAL, "trials": len(results),
            "trials_with_all_slots": sum(r[-1] is not None for r in results),
            "ordered_totals_sha256": digest(packed(results).encode()), "accounting": _accounting(groups)}


def verify(deep=False):
    require(seal(CERTIFICATE) == SEAL, "certificate digest")
    proof = read_json(CERTIFICATE)
    require(proof["case_manifest"] == records.SEAL, "wrong case release")
    if deep:
        require(proof == recompute(), "independent counts have changed")
    return proof


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path)
    args = cli.parse_args()
    if args.out:
        require(not args.out.exists(), "fresh path required")
        write_json(args.out, recompute())
        print(seal(args.out))
    else:
        print(packed(verify(deep=True)))
