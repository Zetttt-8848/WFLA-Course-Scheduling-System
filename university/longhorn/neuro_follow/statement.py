"""Conditional capacity identity and descriptive distributions with the incumbents held fixed."""

from __future__ import annotations

from collections import Counter, defaultdict
import csv
from pathlib import Path

from ...berkeley.econ_check import compare, distribution
from . import KEYS, POLICIES, quotas, require, v1
from .release import flags, identified, paired, rows, timely
from .review import expand, metrics

MODES = ("first", "protected", *POLICIES)
LABELS = {
    "long_gaps": "Gaps of at least 90 min",
    "missed_lunch": "Days without a lunch break",
    "continuous": "Longest stretch (min)",
    "outside_9_17": "Early or late minutes",
    "building_changes": "Building changes",
    "days": "Days on campus",
    "peak": "Busiest day (min)",
    "adjacent": "Adjacent long classes",
}


def partition(panel):
    """Recheck the hypotheses using the reviewed block certificate. No fresh route search."""
    cert = panel["cert"]
    c = len(cert["principal"])
    require(c > 0, "Empty CS cut")
    unit_n = min(v1.CFG["cohort_sizes"])
    position = list(v1.cohorts()).index((unit_n, 1))
    members = expand(cert, cert["controls"][position]["protected"], unit_n)
    paths = tuple(k for k in members if k is not None)
    require(len(paths) == c and {cert["routes"][k]["pool"] for k in paths} == set(range(c)),
            "No simultaneous unit witness at the cut")
    require(not any(i in paths and j in paths for i, j in cert["conflicts"]), "Competing physical holds")
    require(len({u for k in paths for u in cert["routes"][k]["keys"]}) == c * len(v1.CFG["slots"]),
            "A registration occurs twice")
    return paths


def frontier(panel, n, q):
    """A derived step function for identical requests. This makes no new empirical trial."""
    require(type(q) is int and q >= 0, "A hypothetical uniform quota is a nonnegative integer")
    witnesses = partition(panel)
    target, previous, threshold = quotas(n, len(witnesses))
    remaining = n
    used = []
    for route in witnesses:
        allocated = min(remaining, q)
        if allocated:
            used.append([allocated, route])
        remaining -= allocated
    if remaining:
        used.append([remaining, None])
    complete = n - remaining
    require(complete == min(n, q * len(witnesses)) and sum(k for k, _ in used) == n,
            "Constructed count differs from shared supply")
    return dict(N=n, q=q, K=complete, groups=len(witnesses), required=target,
                minimum_uniform_quota=threshold, minimum_for_all=(n + len(witnesses)-1)//len(witnesses),
                reaches_target=100*complete >= 95*n, blocks=used, pass_95=None, observed_net_quota=None)


def differences(source, after):
    require(len(source) == len(after), "Unmatched sample lengths")
    changes = [b-a for a, b in zip(source, after, strict=True)]
    return dict(before=distribution(source), after=distribution(after), delta=distribution(changes),
                total_delta=sum(changes), better=sum(v < 0 for v in changes),
                equal=sum(v == 0 for v in changes), worse=sum(v > 0 for v in changes))


def review_all(panels):
    """Aggregate repeated student-trial pairs. Count both old baselines, never merge their schedules."""
    active = {mode: defaultdict(list) for mode in MODES}
    watch = {mode: Counter() for mode in MODES}
    improved = Counter()
    flat = Counter()
    support = Counter()
    supply = Counter()
    losses = Counter()
    total = participants = completed = comparisons = permutations = feasible = 0
    pressure = []
    changed = Counter()
    example = {}
    for panel in panels:
        cert = panel["cert"]
        cut = partition(panel)
        for cell, old in zip(panel["cells"], cert["controls"], strict=True):
            n, q = cell["N"], cell["q"]
            total += 1
            participants += n
            group = {mode: expand(cert, blocks, n) for mode, blocks in old.items()}
            for policy in POLICIES:
                rec = cell["policies"][policy]
                value = rec["value"]
                group[policy] = identified(panel, value)
                improved[policy] += int(rec["log"]["chosen_cost"] < rec["log"]["start_cost"])
                flat[policy] += int(rec["log"]["chosen_cost"] == rec["log"]["start_cost"])
                pressure.append(cell["elapsed"])
                comparisons += 1
                permutations += rec["log"]["orders"]
                feasible += rec["log"]["feasible"]
                support[policy] += int(timely(panel, cell) and 100*value["K"] >= 95*n)
                losses[policy] += value["held"]["external_component_pair_days"]
                if panel["key"] == ["print", "calendar_week", 0] and (n, q) == (48, 8):
                    example[policy] = paired(panel, old, value)
            profile = {m: metrics(cert, group[m]) for m in MODES}
            if panel["key"] == ["print", "calendar_week", 0] and (n, q) == (48, 8):
                example["base"] = compare(profile["first"], profile["protected"], guarded=True)
            current = profile["first"].keys()
            require(all(profile[m].keys() == current for m in MODES), "Different matched identities")
            completed += len(current)
            for m in MODES:
                watch[m].update(flags(panel, group[m]))
                for i in sorted(current):
                    for k in KEYS:
                        active[m][k].append(profile[m][i][k])
                changed[m] += sum(a != b for a, b in zip(group["protected"], group[m], strict=True))
            expected = min(n, len(cut)*q)
            require(len(current) == expected, "Unexpected original service below CS upper bound")
        for s in panel["sensitivity"]:
            values = [r["value"] for r in s["trials"]]
            for v in values:
                represented = frontier(panel, v["N"], v["q"])
                require(represented["K"] == v["K"] and represented["blocks"] == v["blocks"],
                        "Arithmetic witness differs from an actual quota trial")
            a, b = values
            confirmed = timely(panel, s) and a["upper"] < s["required"] <= b["K"]
            supply[s["N"], s["required"], a["q"], a["K"], b["q"], b["K"], confirmed] += 1
    effects = {(source, policy): {k: differences(active[source][k], active[policy][k]) for k in KEYS}
               for source in ("first", "protected") for policy in POLICIES}
    return dict(panels=len(panels), original_cells=total, original_N=participants, complete=completed,
                comparisons=comparisons, orders=permutations, placed_orders=feasible, watch=watch,
                effects=effects, example=example, improved=improved, flat=flat, met=support,
                external_days=losses, changed=changed, supply=supply, max_cohort=max(pressure))


def export_tables(panels, out):
    """No registration numbers, personal IDs, instructor labels or source file paths."""
    records, pairs, trace, coverage = [], [], [], []
    for panel in panels:
        cert = panel["cert"]
        edition, cycle, walk = panel["key"]
        header = dict(edition=edition, rotation=cycle, transfer_min=walk)
        for cohort, method, trial, old in rows(panel):
            v = trial["value"]
            tag = dict(**header, N=v["N"], q=v["q"], method=method)
            ids = identified(panel, v)
            cutoff = frontier(panel, v["N"], v["q"])
            records.append(dict(**tag, K=v["K"], unmet=v["N"]-v["K"], conditional_upper=v["upper"],
                                conditional_target=cutoff["required"], hypothetical_threshold=cutoff["minimum_uniform_quota"],
                                timely=timely(panel, cohort), hard_in_scope=v["hard"], authentic_pass_95=None,
                                evidence_type="public_simulation", missing_finals=v["missing_finals"],
                                missing_staff_labels=v["missing_labels"], external_overlaps=v["held"]["external_component_pair_days"],
                                prep_s=panel["timing"]["preparation_s"], cohort_s=cohort["elapsed"],
                                solve_s=trial["solve_s"], audit_s=trial["audit_s"], peak_mib=panel["peak_mib"]))
            coverage.append(dict(**tag, **flags(panel, ids)))
            for i, (count, route) in enumerate(v["blocks"]):
                measures = (cert["routes"][route]["metrics"] if route is not None else [None]*len(KEYS))
                trace.append(dict(**tag, block=i+1, people=count, complete=route is not None,
                                  **dict(zip(KEYS, measures, strict=True))))
            if old is None:
                continue
            for before, audit in paired(panel, old, v).items():
                for metric, measures in audit["metrics"].items():
                    pair = dict(**tag, comparator=before, metric=metric,
                                paired=audit["common"], lost=audit["lost"], gained=audit["newly_complete"],
                                better=measures["better"], worse=measures["worse"])
                    for side in ("before", "after", "delta"):
                        for kind, val in measures[side].items():
                            if kind != "n":
                                pair[side + "_" + kind] = val
                    pairs.append(pair)
    folder = Path(out)
    folder.mkdir(parents=True, exist_ok=False)
    sizes = {}
    for name, contents in (("cells", records), ("paired", pairs), ("blocks", trace), ("later", coverage)):
        with (folder / (name+".csv")).open("x", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, list(contents[0]))
            writer.writeheader()
            writer.writerows(contents)
        sizes[name] = len(contents)
    return sizes
