"""Exact dual checks over every registration class and the full ordinal chain."""

from __future__ import annotations

from collections import Counter
from datetime import datetime

from .. import finite
from ..residual.audit import find_loads
from ..residual.population import case, decode
from ..review import fingerprint, natural
from . import require


def standards(data, menu):
    limits = [data.before[j[0]] for j in (data.permanent, data.supplied)]
    require(len(data.permanent) == len(data.supplied) == data.q, "Mixed incumbent group")
    profiles = []
    for group, cap in zip((data.permanent, data.supplied), limits, strict=True):
        require(all(data.before[j] == cap for j in group), "Nonuniform demand requires separate pricing")
        profiles.append([keys for keys, values in menu["profiles"] if
                         not any(y > x for y, x in zip(values, cap, strict=True))])
    profiles.append([row for row, _ in menu["profiles"]])
    require(all(profiles), "Removed a protected witness")
    return profiles


def compulsory(eligible, menu):
    """A resource is forced in a profile iff every choice in at least one slot needs it."""
    classes = {k[0]: set(k) for k in menu["classes"]}
    must = [[], []]
    for i, claim in enumerate(menu["resources"]):
        keys = {h for h, options in classes.items() if options.issubset(claim)}
        if keys:
            for j, group in enumerate(eligible[:2]):
                if all(keys.intersection(row) for row in group):
                    must[j].append(i)
    require(not set(must[0]).intersection(must[1]), "Two earlier blocks require the same full claim")
    return must


def verify_price(menu, data, families, receipt):
    items = receipt["prices"]
    require(items == sorted(items) and len(dict(items)) == len(items), "Duplicate seat weight")
    tally = Counter()
    supply = 0
    for i, units in items:
        require(natural(i) and i < len(menu["resources"]) and natural(units) and units > 0,
                "Unknown resource or invalid integer price")
        for token in menu["resources"][i]:
            tally[token] += units
        supply += units * data.q
    minima = {row[0]: min(tally[k] for k in row) for row in menu["classes"]}
    costs = [min(sum(minima[h] for h in path) for path in group) for group in families]
    a, b, c = costs
    capacity = [x for x in range(data.additional + 1) if (a+b)*data.q + c*x <= supply]
    require(capacity and receipt["stock"] == supply and receipt["floors"] == costs
            and receipt["support"] == [len(group) for group in families] and receipt["upper"] == max(capacity),
            "Invalid certificate for joint headroom")
    return max(capacity)


def check(data, menu, proof):
    if not data.additional:
        require(proof is None, "Saturated cohort acquired a price bound")
        return 0
    demand = standards(data, menu)
    forced = compulsory(demand, menu)
    require(proof["initial"]["prices"] == [[i, 1] for i in sorted(forced[0]+forced[1])],
            "Unavoidable resource list changed")
    first = verify_price(menu, data, demand, proof["initial"])
    best = verify_price(menu, data, demand, proof["selected"])
    require(best <= first, "Discarded earlier valid upper bound")
    return best


def counts(data, previous, proposed, loads):
    require(len(proposed) == len(loads) == data.n and
            all(bool(p) == bool(v) for p, v in zip(proposed, loads, strict=True)), "Incomplete demand")
    require(all(not proposed[j] for j in data.pending), "An unresolved case was relabeled")
    admitted = tuple(i for i in data.wait if proposed[i])
    require(admitted == data.wait[:len(admitted)] and len(admitted) <= data.additional,
            "Wrong request order or extra service")
    require(admitted or proposed == data.route, "Needless relocation without any new service")
    changes = Counter()
    records = previous["cert"]["routes"]
    both = 0
    for i in range(data.n):
        if loads[i] is not None:
            require(loads[i][-2:] == (270, 0), "Changed primary workload")
        before = data.before[i]
        if before is None:
            continue
        require(loads[i] and all(y <= x for x, y in zip(before, loads[i], strict=True)),
                "Earlier person lost service or individual workload ceiling")
        if data.route[i] == proposed[i]:
            require(before == loads[i], "Unchanged assignment evaluated differently")
        if i in data.permanent:
            first = records[data.initial[i]]["metrics"]
            prior = records[data.prior[i]]["metrics"]
            require(all(x <= y for x, y in zip(loads[i], prior, strict=True)), "v1b guarantee lost")
            dual = all(x <= y for x, y in zip(loads[i], first, strict=True))
            require(dual or any(x > y for x, y in zip(before, first, strict=True)), "Previous dual status lost")
            both += int(dual)
            group = "recovered" if i in data.disrupted else "unaffected"
        else:
            group = "supplied"
        if data.route[i] != proposed[i]:
            changes[group] += 1
            changes["switches"] += sum(x != y for x, y in zip(data.route[i], proposed[i], strict=True))
    returned = len(data.permanent)
    previous_first = len(data.supplied)
    renewed = sum(bool(row) for row in proposed)
    require(renewed == returned+previous_first+len(admitted) <= data.cap, "Changed earlier identities")
    return dict(N=data.n, K=renewed, extra=len(admitted), retained=returned, old_first=previous_first,
                originally_unserved=len(data.wait)+previous_first, unresolved=len(data.pending), both=both,
                waiting=len(data.wait)-len(admitted), affected=len(data.disrupted),
                recovered=len(data.disrupted)-len(data.pending), newly_unserved=0, switches=changes["switches"],
                moved_unaffected=changes["unaffected"], moved_recovered=changes["recovered"],
                moved_first_service=changes["supplied"])


def check_cell(data, menu, parent, incumbent, receipt):
    placed = decode(data, receipt["edits"])
    result = counts(data, parent, placed, find_loads(data, menu, placed))
    require(receipt["analysis"] == result and receipt["q"] == data.q and receipt["headroom"] == data.additional,
            "Published demand or movement altered")
    require(all(result[k] == incumbent[k] for k in ("affected", "recovered", "both")),
            "Prior recovery or dual protection changed")
    ceiling = check(data, menu, receipt["proof"])
    require(result["extra"] <= ceiling == receipt["upper"], "Independent upper bound failed")
    body = receipt["audit"]
    staff = body["held"]
    require(body["hard_violations"] == 0 and body["credit_total"] == 17*result["K"]
            and body["N"] == data.n and body["K"] == result["K"] and body["coverage_upper"] == data.cap
            and body["known_finals"] + body["missing_finals"] == 6*result["K"]
            and 0 <= body["max_pool_use"] <= data.q and staff["added_load"] == staff["modified_periods"] == 0
            and staff["available_seats"] is staff["verified_staff"] is None
            and body["distinct_numbers"] == staff["numbers"] == len({u for row in placed for u in row})
            and fingerprint(body["assignment_hash"]) and fingerprint(body["timetable_hash"]), "Changed dated check")
    logs = receipt["log"]
    require(logs["cp"] in ("NOT_NEEDED", "OPTIMAL", "FEASIBLE", "UNKNOWN", "TIMEOUT")
            and logs["lp"] in ("NOT_NEEDED", "PRICES_ONLY", "UNAVAILABLE", "UNRESOLVED", "TIMEOUT"),
            "Unknown computation status")
    require(all(finite(receipt[k]) for k in ("elapsed", "solve_s", "audit_s"))
            and receipt["solve_s"] + receipt["audit_s"] <= receipt["elapsed"] + 1e-6, "Missing measured time")
    return True


def validate(previous, parent, old, panel):
    require(panel["key"] == parent["key"] == previous["key"] == old["key"]
            and datetime.fromisoformat(panel["started"]).utcoffset() is not None, "Missing panel key")
    for i, (entry, prior) in enumerate(zip(panel["cells"], old["cells"], strict=True)):
        d = case(parent, previous, i)
        earlier = prior["trials"]["protected"]
        require(not earlier["edits"] and not earlier["upper"], "v1d incumbent has changed")
        check_cell(d, old["menu"], parent, earlier["counts"], entry)
    require(all(finite(panel[k]) for k in ("preparation_s", "elapsed", "peak_mib")) and panel["peak_mib"] > 0
            and panel["preparation_s"] + sum(s["elapsed"] for s in panel["cells"]) <= panel["elapsed"] + 1e-6,
            "Invalid panel budget")
    return True
