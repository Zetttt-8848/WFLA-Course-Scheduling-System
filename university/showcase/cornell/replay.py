"""Opt-in, in-memory recertification of the published Cornell slot experiments.

The original worker reconstructs each coloring. The checker here does not use
its graph, score, colors-to-people cache or audit functions to count results.
Only anonymous totals by slot survive. No archive rows or labels are written.
"""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ARCHIVE = HERE / "replay.json"
INPUT = "e6de6ac8e3104f3e9a5e0778681229f58c56fdf46ae80d52fcff92e7d35242c6"
CLUSTERS = "8a5bb253afefac29edafcce2b2d7b91c69770bb7d9927a2862163b1333db6f3c"


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(data):
    return sha256(json.dumps(data, sort_keys=True, separators=(",", ":"),
                             allow_nan=False).encode("ascii")).hexdigest()


def reconstruct(graph, k, archived):
    # Recreate a submitted solution at its recorded stopping point. Never
    # substitute a fresh successful run, or a result from another budget.
    from ...ithaca import balance, cluster_study as solver, coloring, dense
    starts = [solver.saturation(graph, k), coloring.greedy(graph, k)]
    need([digest(a) for a in starts] == [z["assignment_digest"] for z in archived["controls"]],
         "Starting plan changed")
    _, removed = dense.core(graph, k)
    result = solver.run_child(dict(
        n=graph.nodes, k=k, baskets=graph.baskets, order=removed,
        first=starts[0], second=starts[1], rngSeed=solver.SEED,
        stepLimit=solver.quota(graph.nodes), generationLimit=solver.GENERATIONS,
        wallMilliseconds=1e12, replay=archived["trace"]["history"]), 180)
    labels = tuple(result["assignment"])
    need(result["trace"] == archived["trace"] and
         digest(labels) == archived["repaired"]["assignment_digest"], "Worker replay differs")
    if archived["balance"] is not None:
        sweeps = min(512, (solver.STEPS-result["trace"]["steps"]) // (graph.nodes+2))
        labels, counters = balance.balance(graph, labels, k, max_steps=sweeps)
        need(counters == archived["balance"], "Load balancing replay differs")
    need(digest(labels) == archived["final"]["assignment_digest"], "Assignment replay differs")
    return labels, starts[archived["selected"]]


def project(baskets, codes, scope):
    """Build independent baskets from the public incidence reader, without the solver graph."""
    need(scope in {"joint", "bracket"}, "Bad scope")
    group = [(tuple(row), level) for row, level in zip(baskets, codes, strict=True)
             if scope == "joint" or level == "0"]
    keys = sorted({v for row, _ in group for v in row})
    positions = {v: j for j, v in enumerate(keys)}
    return [(tuple(sorted(positions[v] for v in row)), level) for row, level in group], len(keys)


def summarize(group, size, labels, prior, slots):
    """Check each hyperedge, then cross-check all clear-row mergers two ways."""
    need(len(labels) == len(prior) == size and
         all(type(v) is int and 0 <= v < slots for a in (labels, prior) for v in a),
         "Unknown or unassigned class")
    # Bitsets are local. A slot can contain many classes, but in a clear plan
    # one person can only attend one of them.
    people = [0] * slots
    attendance = [0] * slots
    classes = [0] * slots
    for t in labels:
        classes[t] += 1
    seen = set()
    overlaps, distinct = Counter(), Counter()
    affected = gained = lost = control = 0
    by_group = Counter()
    for i, (basket, level) in enumerate(group):
        need(level in {"0", "1"} and len(set(basket)) == len(basket) > 0 and
             min(basket) >= 0 and max(basket) < size, "Invalid registration basket")
        assigned = [labels[v] for v in basket]
        before = len({prior[v] for v in basket}) < len(basket)
        after = len(set(assigned)) < len(basket)
        affected += after
        control += before
        gained += before and not after
        lost += after and not before
        band = "1-3" if len(basket)<4 else "4-5" if len(basket)<6 else "6-7" if len(basket)<8 else "8+"
        by_group[level + "/" + band] += after
        for t in assigned:
            attendance[t] += 1
            people[t] |= 1 << i
        for x, y in combinations(basket, 2):
            u, v = sorted((labels[x], labels[y]))
            overlaps[u, v] += 1
            edge = (min(x, y), max(x, y))
            if edge not in seen:
                distinct[u, v] += 1
                seen.add(edge)
    same = [(j, j) for j in range(slots)]
    record = dict(assignment=digest(labels), affected=affected, control=control, gained=gained,
                  lost=lost, by_group=dict(sorted(by_group.items())), occupancy=attendance,
                  simultaneous=classes, edges=len(seen), weighted=sum(overlaps.values()),
                  collisions=sum(overlaps[k] for k in same), clashing_edges=sum(distinct[k] for k in same),
                  mergers=None)
    if not affected:
        need([x.bit_count() for x in people] == attendance, "A student appears twice in a slot")
        records = []
        for u, v in combinations(range(slots), 2):
            both = (people[u] & people[v]).bit_count()
            need(both == overlaps[u, v] and both >= distinct[u, v], "Merge checks disagree")
            # Only slot aggregates in lexicographic triangle order.
            records.append([both, distinct[u, v]])
        record["mergers"] = records
    return record


def check_record(row, counts, archive):
    out = archive["final"]
    totals = out["totals"]
    need(row["edges"] == counts["edges"] and row["weighted"] == counts["weighted"] and
         row["assignment"] == out["assignment_digest"] and
         all(row[k] == out[k] for k in ("occupancy", "simultaneous")) and
         all(row[k] == totals[k] for k in ("affected", "gained", "lost")) and
         row["control"] == archive["controls"][archive["selected"]]["affected"] and
         row["collisions"] == totals["weighted"] and row["clashing_edges"] == out["edges"] and
         row["by_group"] == {k: x["affected"] for k, x in out["by_level_load"].items()},
         "Independent incidence recount disagrees")


def run():
    from ...ithaca import cluster_results, coloring, study
    from ...provenance.cornell_enrollment import aggregate
    submitted = cluster_results.load()
    need(digest(submitted) == CLUSTERS and
         submitted["registration"]["sha256"] == aggregate.CSV_SHA == INPUT, "Unknown archive")
    baskets, codes, _ = study.source()
    rows = []
    for scope in ("joint", "bracket"):
        counts = submitted["graphs"][scope]
        group, size = project(baskets, codes, scope)
        need(len(group) == counts["people"] and size == counts["classes"], "Projection mismatch")
        graph = coloring.build(baskets, codes, scope)
        for trial in submitted["results"]:
            if trial["case"]["scope"] != scope:
                continue
            need(trial["in_time"] and not trial["error"], "Unusable recorded trial")
            k = trial["case"]["slots"]
            labels, prior = reconstruct(graph, k, trial["result"])
            row = summarize(group, size, labels, prior, k)
            check_record(row, counts, trial["result"])
            rows.append(dict(scope=scope, slots=k, **row))
            print(scope, k, "reproduced", row["affected"], "affected,",
                  len(row["mergers"] or []), "slot pairs", flush=True)
            del labels, prior
        del group, graph
    need(len(rows) == 16, "Lost a trial")
    return dict(input_sha256=INPUT, published_sha256=CLUSTERS, records=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export", action="store_true", help="Replace the public aggregate replay file")
    args = parser.parse_args()
    result = run()
    if args.export:
        ARCHIVE.write_text(json.dumps(result, sort_keys=True, separators=(",", ":"), allow_nan=False)
                           + "\n", encoding="utf8", newline="\n")
    else:
        need(result == json.loads(ARCHIVE.read_text("utf8")), "Recorded aggregate differs")
    print("Verified aggregate digest", digest(result))


if __name__ == "__main__":
    main()
