"""Verify exact seat prices, cohort order, movement and prior guarantees without importing the solver."""

from __future__ import annotations

from collections import Counter
from datetime import datetime

from ...neuro_data import route_load
from .. import finite
from ..events.rules import gate
from ..review import fingerprint
from . import TIERS, as_tuple, require
from .catalogue import check_portable
from .population import case, decode


def verify_price(data, menu, tier, proof):
    if not data.additional:
        require(proof is None, "Already saturated case changed")
        return 0
    # Remove the original q-place commitments from every registration and room, graph-free.
    fixed = Counter(k for j in data.fixed(tier) for k in data.route[j])
    weights = dict(proof["prices"])
    require(all(type(i) is int and 0 <= i < len(menu["resources"]) and type(w) is int and w > 0
                for i, w in weights.items())
            and proof["prices"] == [[i, weights[i]] for i in sorted(weights)], "Malformed integer prices")
    blocked = set()
    total = 0
    tariff = Counter()
    for i, group in enumerate(menu["resources"]):
        occupied = sum(fixed[k] for k in group)
        require(occupied in (0, data.q), "Unexpected partial protected block")
        if occupied:
            blocked.update(group)
            require(i not in weights, "Priced an unusable resource")
        for k in group:
            tariff[k] += weights.get(i, 0)
        total += data.q * weights.get(i, 0)
    cheapest = {}
    for row in menu["classes"]:
        choices = [tariff[k] for k in row if k not in blocked]
        if choices:
            cheapest[row[0]] = min(choices)
    floors, qualifying = [], []
    guard = data.before[data.supplied[0]]
    for heads, metrics in menu["profiles"]:
        if any(h not in cheapest for h in heads):
            continue
        base_price = sum(cheapest[h] for h in heads)
        floors.append(base_price)
        if tier == "protected" and not any(x > y for x, y in zip(metrics, guard, strict=True)):
            qualifying.append(base_price)
    protected = len(data.supplied) if tier == "protected" else 0
    require(not protected or qualifying, "Lost a known complete group")
    a = min(qualifying, default=0)
    b = min(floors, default=0)
    ceiling = data.additional if floors else 0
    if b:
        # Bound as an integer by testing the inequality at every possible count. No dual solver here.
        ceiling = max(x for x in range(ceiling+1) if protected*a + x*b <= total)
    require(proof == dict(upper=ceiling, old_floor=a, new_floor=b, stock=total, prices=proof["prices"],
                          new_profiles=len(floors), protected_profiles=len(qualifying)),
            "Invalid residual-service inequality")
    return ceiling


def find_loads(data, menu, paths):
    if not data.additional:
        require(paths == data.route, "A zero-headroom cohort must stay unchanged")
        return data.before
    physical = Counter(k for path in paths for k in path)
    require(all(sum(physical[k] for k in group) <= data.q for group in menu["resources"]),
            "A number or simultaneous room ceiling was exceeded")
    code = {k: group[0] for group in menu["classes"] for k in group}
    index = {tuple(heads): tuple(score) for heads, score in menu["profiles"]}
    after = []
    for path in paths:
        if path:
            require(all(k in code for k in path), "Out-of-scope registration")
            key = tuple(code[k] for k in path)
            require(key in index, "No six-course clock witness")
            after.append(index[key])
        else:
            after.append(None)
    return after


def counts(parent, data, tier, paths, loads):
    require(len(paths) == len(loads) == data.n and all(bool(p) == bool(m)
            for p, m in zip(paths, loads, strict=True)), "Incomplete attendance ledger")
    require(all(paths[j] == data.route[j] for j in data.fixed(tier)), "Changed a locked placement")
    require(all(not paths[j] for j in data.pending), "Unresolved service relabeled as first service")
    additions = tuple(j for j in data.wait if paths[j])
    require(additions == data.wait[:len(additions)], "A previous waiter was skipped")
    held = len(data.supplied) + len(data.permanent)
    served = sum(bool(p) for p in paths)
    both = restored = 0
    records = parent["cert"]["routes"]
    for j, load in enumerate(loads):
        if data.before[j] is not None:
            require(load is not None and all(v <= w for v, w in zip(load, data.before[j], strict=True)),
                    "An earlier placement or personal ceiling was lost")
            if paths[j] == data.route[j]:
                require(load == data.before[j], "Unchanged course assignment with a different load")
        if load:
            require(load[-2:] == (270, 0), "A primary timetable condition was lost")
        if j in data.permanent:
            require(all(v <= w for v, w in zip(load, records[data.prior[j]]["metrics"], strict=True)),
                    "The original v1b workload guarantee changed")
            both += int(all(v <= w for v, w in zip(load, records[data.initial[j]]["metrics"], strict=True)))
            restored += int(j in data.disrupted)
    require(served == held + len(additions) <= data.cap, "Spare seat arithmetic invalid")
    require(restored + len(data.pending) == len(data.disrupted), "Changed disruption accounting")
    old_changed = [i for i in data.supplied if paths[i] != data.route[i]]
    differences = sum(v != w for i in old_changed for v, w in zip(paths[i], data.route[i], strict=True))
    return dict(N=data.n, K=served, prior=held, additional=len(additions), already_supplied=len(data.supplied),
                retained=len(data.permanent), previously_blank=len(data.supplied)+len(data.wait),
                still_waiting=len(data.wait)-len(additions), earlier_unresolved=len(data.pending),
                changed=len(old_changed), changed_registrations=differences, recovered=restored, both=both,
                affected=len(data.disrupted), newly_unserved=0)


def inspect(review, data, paths):
    """Recount from the actual projection dates, after disaggregating all seat flows."""
    real = [tuple(review.names[k] for k in selected) for selected in paths]
    scores, values = review.audit.verify(data.n, data.q, real)
    for route in set(real):
        if route:
            require(not gate(review.audit, route), "Unreviewed course or assessment")
            require(review.audit.test_number_set(route) == route_load(review.study, route), "Busy-day disagreement")
    held = review.held.check(u for r in real for u in r)
    require(scores["room_cut"] == review.groups, "Principal upper-bound partition changed")
    fields = ("K", "N", "hard_violations", "credit_total", "distinct_numbers", "max_pool_use",
              "assignment_hash", "timetable_hash", "coverage_upper", "known_finals", "missing_finals")
    audit = {k: scores[k] for k in fields}
    audit["held"] = held
    return audit, [as_tuple(values[j]) if j in values else None for j in range(data.n)]


def check_entry(parent, data, body, menu):
    require((body["N"], body["q"]) == (data.n, data.q) and body["headroom"] == data.additional
            and set(body["trials"]) == set(TIERS), "Altered demand, quota or experiment")
    elapsed = 0
    previous = None
    for tier in TIERS:
        trial = body["trials"][tier]
        paths = decode(data, trial["edits"])
        values = find_loads(data, menu, paths)
        state = counts(parent, data, tier, paths, values)
        audit = trial["audit"]
        held = audit["held"]
        require(trial["counts"] == state and audit["N"] == data.n and audit["K"] == state["K"]
                and audit["credit_total"] == 17 * state["K"] and audit["coverage_upper"] == data.cap
                and audit["hard_violations"] == 0 and 0 <= audit["max_pool_use"] <= data.q
                and audit["distinct_numbers"] == held["numbers"] == len({v for p in paths for v in p})
                and audit["known_finals"] + audit["missing_finals"] == 6 * audit["K"]
                and fingerprint(audit["timetable_hash"]) and fingerprint(audit["assignment_hash"])
                and held["modified_periods"] == held["added_load"] == 0
                and held["verified_staff"] is held["available_seats"] is None, "Published audit mismatch")
        upper = verify_price(data, menu, tier, trial["proof"])
        require(state["additional"] <= upper == trial["upper"], "Published bound violated")
        if previous is not None:
            require(state["additional"] >= previous["counts"]["additional"]
                    and (state["additional"] > previous["counts"]["additional"]
                         or previous["edits"] == trial["edits"]), "Lost locked proposal")
        log = trial["log"]
        require(log["cp"] in {"NOT_NEEDED", "OPTIMAL", "FEASIBLE", "UNKNOWN", "TIMEOUT"}
                and log["lp"] in {"NOT_NEEDED", "PRICES_ONLY", "TIMEOUT", "UNAVAILABLE", "UNRESOLVED"}
                and finite(trial["solve_s"]) and finite(trial["audit_s"]), "Missing stage timing or outcome")
        elapsed += trial["solve_s"] + trial["audit_s"]
        previous = trial
    require(finite(body["elapsed"]) and elapsed <= body["elapsed"] + 1e-6, "Case runtime not balanced")
    return True


def validate(parent, previous, panel):
    require(panel["key"] == parent["key"] == previous["key"]
            and datetime.fromisoformat(panel["started"]).utcoffset() is not None, "Unknown panel")
    roster = [case(parent, previous, i) for i in range(len(previous["cells"]))]
    require(any(c.additional for c in roster) == (panel["menu"] is not None), "Unexpected clock scope")
    if panel["menu"] is not None:
        check_portable(panel["menu"], parent)
    for data, cell, prior in zip(roster, panel["cells"], parent["cells"], strict=True):
        check_entry(parent, data, cell, panel["menu"])
        old = prior["stages"]["residual"]["result"]
        require(all(all(t["counts"][k] == old[k] for k in ("affected", "recovered", "both"))
                    for t in cell["trials"].values()), "Prior recovery or both old guarantees changed")
    require(all(finite(panel[k]) for k in ("elapsed", "preparation_s", "peak_mib")) and panel["peak_mib"] > 0
            and panel["preparation_s"] + sum(c["elapsed"] for c in panel["cells"]) <= panel["elapsed"] + 1e-6,
            "Insufficient timing or memory evidence")
    return True
