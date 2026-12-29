"""Paired service, movement and workload summaries, preserving all original cohort cells."""

from __future__ import annotations

from collections import Counter, defaultdict
from pathlib import Path
import csv

from ....berkeley.econ_check import distribution
from ..residual.audit import find_loads
from ..residual.measures import contrast
from ..residual.population import case, decode
from ..statement import differences
from . import KEYS, require
from .release import rows
from .study import reference


def instances(panels):
    for (_, previous, parent, fixed), panel in zip(reference(), panels, strict=True):
        require(parent["key"] == panel["key"], "Different panels")
        archive = parent["cert"]["routes"]
        for i, (entry, public) in enumerate(zip(panel["cells"], rows(panel), strict=True)):
            data = case(parent, previous, i)
            now = find_loads(data, fixed["menu"], decode(data, entry["edits"]))
            if data.additional:
                simple_bound(data, fixed["menu"], entry["proof"]["selected"])
            groups = {
                "first": {j: tuple(archive[data.initial[j]]["metrics"]) for j in data.permanent},
                "all": {j: tuple(archive[data.prior[j]]["metrics"]) for j in data.permanent},
                "unaffected": {j: data.before[j] for j in data.permanent if j not in data.disrupted},
                "recovered": {j: data.before[j] for j in data.permanent if j in data.disrupted},
                "supplied": {j: data.before[j] for j in data.supplied}}
            yield panel, entry, public, groups, now, [now[j] for j in data.wait if now[j]]


def simple_bound(data, menu, selected):
    """Check the short certificate by set inclusion, separate from the price verifier."""
    units = selected["prices"]
    require(len(units) == 3 and all(v == 1 for _, v in units), "Expected three unit claims")
    resources = [set(menu["resources"][i]) for i, _ in units]
    classes = {g[0]: set(g) for g in menu["classes"]}
    # Clock tuple order in this path is C S, chemistry lecture, mathematics,
    # biology, chemistry lab and signature course.
    positions = defaultdict(set)
    for path, _ in menu["profiles"]:
        for j, key in enumerate(path):
            for u in classes[key]:
                positions[u].add(j)
    require(resources == [{6, 7, 8}, {266, 268}, {269, 275, 276}], "Unexpected claim membership")
    require([set.union(*(positions[k] for k in group)) for group in resources] == [{3}, {0}, {0}],
            "Subject coverage changed")
    for group in (data.permanent, data.supplied):
        require(len(group) == data.q and len({data.before[j] for j in group}) == 1,
                "Cannot use a homogeneous q-block")
    require(data.additional <= data.q, "Invalid pending population")
    checks = [[], [], []]
    for path, metrics in menu["profiles"]:
        # A claim is required by this profile when at least one entire slot lies in that claim.
        required = sum(any(classes[h].issubset(group) for h in path) for group in resources)
        for i, indices in enumerate((data.permanent, data.supplied)):
            if all(y <= x for y, x in zip(metrics, data.before[indices[0]], strict=True)):
                checks[i].append(required)
        checks[2].append(required)
    require([len(v) for v in checks] == [17, 58, 1142] and [min(v) for v in checks] == [2, 1, 1],
            "Three-claim direct proof does not apply")


def analyze(panels):
    stages = defaultdict(Counter)
    total = Counter()
    proof = Counter()
    arms = Counter()
    loads = defaultdict(lambda: defaultdict(list))
    new = []
    for panel, entry, public, groups, now, extra in instances(panels):
        meta = public["coverage"]
        total.update(entry["analysis"])
        total.update(cases=1, timely=int(meta["timely"]), closed=int(meta["closed"]), threshold=int(meta["threshold_met"]),
            upper=meta["upper_additional"], open_cases=int(meta["headroom"] > 0), headroom=meta["headroom"],
            changed_teacher=meta["changed_teaching_periods"], external=meta["external_pairs"],
            hard=public["hard_violations"], gap=meta["gap"])
        require(entry["analysis"]["extra"] == len(extra), "New recipient count differs")
        if entry["proof"]:
            detail = entry["proof"]["selected"]
            proof[entry["q"], *detail["support"], *detail["floors"], detail["stock"], len(detail["prices"])] += 1
            require(100*meta["primary_upper"] < 95*public["N"], "Open case could change threshold status")
            stages[tuple(panel["key"])].update(cases=1, extra=len(extra), q=entry["headroom"], upper=entry["upper"],
                closed=int(meta["closed"]), changes=sum(v for k, v in meta.items() if k.startswith("moved_")))
        arms[meta["cp"], meta["lp"]] += 1
        for role, previous in groups.items():
            for ordinal, source in previous.items():
                for k, before, after in zip(KEYS, source, now[ordinal], strict=True):
                    loads[role][k].append((before, after))
        new.extend(extra)
    paired = {}
    for role, stats in loads.items():
        paired[role] = {}
        for key, entries in stats.items():
            before, after = zip(*entries, strict=True)
            compared = differences(before, after)
            require(role == "first" or compared["worse"] == 0, "Earlier workload loss")
            paired[role][key] = compared
    fresh = {key: distribution(path[i] for path in new) for i, key in enumerate(KEYS)}
    return dict(summary=total, stages=stages, proof=proof, arms=arms, paired=paired, fresh=fresh)


def export(panels, path):
    data = defaultdict(list)
    for panel, record, row, previous, now, extra in instances(panels):
        edition, rotation, gap = panel["key"]
        primary = dict(edition=edition, rotation=rotation, extra_transfer_minutes=gap, N=row["N"], q=record["q"])
        data["service"].append(dict(**primary, K=row["K"], actual_95=None, evidence_type="public_simulation",
                    hard_in_scope=row["hard_violations"], newly_unserved=row["newly_unserved"],
                    earlier_affected=row["affected"], earlier_recovered=row["recovered"],
                    solve_s=record["solve_s"], audit_s=record["audit_s"], peak_mib=panel["peak_mib"], **row["coverage"]))
        for role, group in previous.items():
            for metric, v in contrast(group, now).items():
                item = dict(**primary, comparator=role, metric=metric, common=len(group), better=v["better"], worse=v["worse"])
                for name in ("before", "after", "delta"):
                    for key in ("mean", "median", "p90", "p95", "maximum"):
                        item[name+"_"+key] = (v[name] or {}).get(key)
                data["matched"].append(item)
        for kind in ("initial", "selected"):
            claim = record["proof"][kind] if record["proof"] else None
            support = claim["support"] if claim else [None]*3
            costs = claim["floors"] if claim else [None]*3
            data["cuts"].append(dict(**primary, source=kind, arithmetic=record["headroom"],
                added=len(extra), upper=claim["upper"] if claim else 0, old_profiles=support[0],
                first_profiles=support[1], new_profiles=support[2], old_floor=costs[0],
                first_floor=costs[1], new_floor=costs[2], weighted_supply=claim["stock"] if claim else None))
    base = Path(path)
    base.mkdir(parents=True, exist_ok=False)
    for name, records in data.items():
        with (base / (name+".csv")).open("x", encoding="utf-8-sig", newline="") as stream:
            table = csv.DictWriter(stream, list(records[0]))
            table.writeheader()
            table.writerows(records)
    return {key: len(v) for key, v in data.items()}
