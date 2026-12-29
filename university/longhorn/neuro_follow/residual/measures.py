"""Descriptive comparisons and local exports by cohort, proof and workload comparator."""

from __future__ import annotations

from collections import Counter, defaultdict
import csv
from pathlib import Path

from ....berkeley.econ_check import distribution
from ..statement import differences
from . import KEYS, TIERS, require
from .audit import find_loads, verify_price
from .population import case, decode
from .release import rows
from .study import reference

PAIRS = ("v1_first", "v1b_all", "v1c_residual", "earlier_first_service")


def single_pool(parent, data, cell, menu):
    """Post-run simplification of the frozen eight-resource proof. No route search."""
    frozen = {u for j in data.permanent for u in data.route[j]}
    unavailable = {u for claim in menu["resources"] if frozen.intersection(claim) for u in claim}
    available = {bucket[0]: set(bucket).difference(unavailable) for bucket in menu["classes"]}
    surviving = [path for path, _ in menu["profiles"] if all(available[h] for h in path)]
    original = cell["trials"]["protected"]["proof"]
    principal = parent["cert"]["principal"]
    require(surviving and len(surviving) == original["new_profiles"], "Different profile headroom")
    choices = set.union(*(available[path[0]] for path in surviving))
    result = []
    for identifier, _ in original["prices"]:
        resource = menu["resources"][identifier]
        if choices.issubset(resource) and any(set(resource).issubset(seat) for seat in principal):
            small = dict(original, prices=[[identifier, 1]], old_floor=1, new_floor=1, stock=data.q)
            require(verify_price(data, menu, "protected", small) == 0, "Reduced price proof differs")
            result.append((identifier, len(choices), len(resource)))
    require(len(result) == 1, "A single priced CS claim was not uniquely identified")
    return result[0]


def context(panels):
    for (_, previous, ancestor), panel in zip(reference(), panels, strict=True):
        require(ancestor["key"] == panel["key"], "Panel order differs from frozen controls")
        records = ancestor["cert"]["routes"]
        exported = iter(rows(panel))
        for i, cell in enumerate(panel["cells"]):
            d = case(ancestor, previous, i)
            if d.additional:
                single_pool(ancestor, d, cell, panel["menu"])
            comparators = {
                "v1_first": {j: tuple(records[d.initial[j]]["metrics"]) for j in d.permanent},
                "v1b_all": {j: tuple(records[d.prior[j]]["metrics"]) for j in d.permanent},
                "v1c_residual": {j: v for j, v in enumerate(d.before) if v},
                "earlier_first_service": {j: d.before[j] for j in d.supplied}}
            for tier in TIERS:
                item = next(exported)
                require(item["coverage"]["method"] == tier, "Mismatched publication order")
                record = cell["trials"][tier]
                paths = decode(d, record["edits"])
                actual = find_loads(d, panel["menu"], paths)
                extra = [actual[j] for j in d.wait if actual[j]]
                require(len(extra) == item["coverage"]["additional"], "First-service mismatch")
                yield panel, cell, tier, item, comparators, actual, extra
        require(next(exported, None) is None, "Unexpected policy record")


def contrast(old, new):
    return {k: differences([v[j] for v in old.values()], [new[i][j] for i in old])
            for j, k in enumerate(KEYS)}


def source(label, row):
    if not label:
        return "count"
    if not label["new_profiles"]:
        return "no_candidate"
    if label["new_floor"] and row["upper_extra"] < row["headroom"]:
        return "price"
    return "count"


def summarize(panels):
    totals = defaultdict(Counter)
    active = defaultdict(Counter)
    evidence = defaultdict(Counter)
    effects = defaultdict(lambda: defaultdict(list))
    codes = defaultdict(Counter)
    gained = defaultdict(list)
    groups = defaultdict(Counter)
    for panel, cell, arm, row, controls, now, extra in context(panels):
        a = row["coverage"]
        usage = totals[arm]
        data = cell["trials"][arm]
        usage.update(cases=1, demand=row["N"], assignments=row["K"], threshold=int(a["threshold_met"]),
                     timely=int(a["timely"]), proven=int(a["proven"]), residual_slots=int(a["headroom"] > 0),
                     affected=row["affected"], restored=row["recovered"], newly_unserved=row["newly_unserved"],
                     hard=row["hard_violations"], zero_service=int(row["K"] == 0))
        usage.update({k: a[k] for k in ("previous_K", "headroom", "additional", "upper_extra", "gap",
            "first_service", "previous_first_service", "v1b_blank", "retained", "earlier_unresolved",
            "still_waiting", "both", "changed_people", "changed_numbers", "instructor_periods_changed", "external_pairs")})
        require(row["K"] + a["still_waiting"] + a["earlier_unresolved"] == row["N"], "Dropped applicant")
        evidence[arm][source(data["proof"], a)] += 1
        codes[arm][a["cp"], a["lp"]] += 1
        groups[arm, cell["N"], cell["q"]].update(cases=1, start=a["previous_K"], K=row["K"],
            demand=row["N"], added=a["additional"], limit=a["upper_extra"], proved=int(a["proven"]))
        if a["headroom"]:
            active[arm, *panel["key"]].update(cases=1, slots=a["headroom"], extra=a["additional"],
                bound=a["upper_extra"], changes=a["changed_people"], proved=int(a["proven"]))
        for label, old in controls.items():
            for i, pre in old.items():
                require(now[i] is not None, "Protected person missing from comparison")
                for key, x, y in zip(KEYS, pre, now[i], strict=True):
                    effects[arm, label][key].append((x, y))
        gained[arm].extend(extra)
    matched = {}
    for pair, samples in effects.items():
        matched[pair] = {}
        for key, values in samples.items():
            before, after = zip(*values, strict=True)
            matched[pair][key] = differences(before, after)
            if pair[1] != "v1_first":
                require(matched[pair][key]["worse"] == 0, "Breach of individual ceiling")
    fresh = {arm: {k: distribution(v[i] for v in gained[arm]) for i, k in enumerate(KEYS)} for arm in TIERS}
    return dict(totals=totals, active=active, proof=evidence, codes=codes, matched=matched, fresh=fresh, groups=groups)


def export(panels, folder):
    tables = defaultdict(list)
    for panel, cell, arm, row, controls, now, extra in context(panels):
        edition, rotation, gap = panel["key"]
        tag = dict(edition=edition, rotation=rotation, extra_transfer_minutes=gap, N=cell["N"], q=cell["q"], arm=arm)
        trial = cell["trials"][arm]
        a = row["coverage"]
        tables["service"].append(dict(**tag, K=row["K"], evidence_type=row["evidence_type"], pass_95=None,
            hard_in_scope=row["hard_violations"], earlier_affected=row["affected"], earlier_recovered=row["recovered"],
            newly_unserved=row["newly_unserved"], solve_s=trial["solve_s"], audit_s=trial["audit_s"],
            peak_mib=panel["peak_mib"], **{k: v for k, v in a.items() if k not in ("method", "scenario_seats")}))
        proof = trial["proof"] or {}
        tables["bounds"].append(dict(**tag, method=source(proof, a), arithmetic=a["headroom"],
            additional=a["additional"], upper=a["upper_extra"], unresolved=a["gap"], proven=a["proven"],
            price_terms=len(proof["prices"]) if proof else None, flexible=proof.get("protected_profiles"),
            eligible=proof.get("new_profiles"), old_floor=proof.get("old_floor"), new_floor=proof.get("new_floor"),
            weighted_supply=proof.get("stock")))
        for name, baseline in controls.items():
            paired = contrast(baseline, now)
            for key, change in paired.items():
                entry = dict(**tag, comparator=name, measure=key, common=len(baseline),
                             better=change["better"], worse=change["worse"])
                for side in ("before", "after", "delta"):
                    for k in ("mean", "median", "p90", "p95", "maximum"):
                        entry[side+"_"+k] = (change[side] or {}).get(k)
                tables["matched"].append(entry)
        for i, key in enumerate(KEYS):
            distribution_ = distribution(r[i] for r in extra) or {}
            tables["additional"].append(dict(**tag, measure=key, n=len(extra),
                **{k: distribution_.get(k) for k in ("mean", "median", "p90", "p95", "maximum")}))
    dest = Path(folder)
    dest.mkdir(parents=True, exist_ok=False)
    for stem, data in tables.items():
        with (dest / (stem + ".csv")).open("x", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, list(data[0]))
            writer.writeheader()
            writer.writerows(data)
    return {name: len(v) for name, v in tables.items()}
