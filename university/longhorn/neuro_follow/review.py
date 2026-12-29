"""Public checks from the selected route classes, block sizes and the frozen first experiment.

Physical calendars and eligibility must additionally be checked by the separate local replay.
This module does not call the path generator or trust a stored status to conclude success.
"""

from __future__ import annotations

from collections import Counter
from datetime import datetime
from itertools import combinations
from math import factorial, perm
import re

from ...berkeley.econ_check import compare
from ...campus.protocol import digest
from . import KEYS, POLICIES, PROTECT, finite, quotas, require, v1

SERIES = ("required", "review", "weekend_location_unknown", "clock_blocked_choices", "adjacent_choices",
          "no_clock_option", "no_clear_option")
MORE = ("p97_lecture", "p97_related", "p97_extra", "p98_omitted", "p98_revised",
        "p98_exception", "p99_home", "p99_final_clash")


def natural(v):
    return type(v) is int and v >= 0


def fingerprint(v):
    return type(v) is str and re.fullmatch(r"[a-f0-9]{64}", v)


def expand(cert, blocks, n):
    ids = []
    previous = -1
    for count, index in blocks:
        require(natural(count) and count > 0 and len(ids) + count <= n, "Invalid block size")
        require(index is None or natural(index) and index < len(cert["routes"]), "Unknown route")
        require(index != previous, "Noncanonical block encoding")
        ids.extend([index] * count)
        previous = index
    require(len(ids) == n, "Incomplete ordinal ledger")
    return ids


def metrics(cert, ids):
    return {i: dict(zip(KEYS, cert["routes"][key]["metrics"], strict=True))
            for i, key in enumerate(ids) if key is not None}


def score(loads):
    return [sum(v[k] for v in loads.values()) for k in KEYS[:5]]


def validate_routes(cert, parent):
    records = cert["routes"]
    groups = cert["principal"]
    parent_cut = parent["cases"][0]["first"]["audit"]["room_cut"]
    require(cert["number_count"] == parent["summary"]["admitted"] + parent["summary"]["excluded"],
            "Print scope changed")
    def index(x):
        return natural(x) and x < cert["number_count"]

    members = [k for g in groups for k in g]
    require(groups == sorted(groups) and list(map(len, groups)) == list(map(len, parent_cut))
            and all(g and sorted(g) == g and all(map(index, g)) for g in groups)
            and len(set(members)) == len(members), "CS partition differs")
    by_number = {k: j for j, g in enumerate(groups) for k in g}
    labels = {}
    hashes = set()
    conflicts = cert["conflicts"]
    require(conflicts == sorted(conflicts) and len(set(tuple(x) for x in conflicts)) == len(conflicts)
            and all(natural(a) and natural(b) and a < b < len(records) for a, b in conflicts),
            "Invalid overlap matrix")
    for i, r in enumerate(records):
        numbers = r["keys"]
        require(len(numbers) == len(set(numbers)) == len(v1.CFG["slots"]) and all(map(index, numbers)),
                "Invalid registration tokens")
        require(r["route_hash"] not in hashes and fingerprint(r["route_hash"]), "Missing or repeated route key")
        hashes.add(r["route_hash"])
        for slot, uid in enumerate(numbers):
            require(labels.setdefault(uid, slot) == slot and (uid in by_number) == (slot == 0),
                    "Slot identity changed")
        require(natural(r["pool"]) and r["pool"] == by_number[numbers[0]], "Incorrect cut membership")
        require(natural(r["parent_finals"]) and r["parent_finals"] <= len(numbers)
                and len(r["metrics"]) == len(KEYS) and all(map(natural, r["metrics"])), "Bad metrics")
        require(set(r["later"]) == set(SERIES + MORE) and all(map(natural, r["later"].values()))
                and all(r["later"][k] <= 1 for k in MORE)
                and r["later"]["p99_final_clash"] <= r["later"]["p99_home"], "Missing later evidence")
        for j in range(i):
            prior = records[j]
            if r["pool"] == prior["pool"] or set(numbers).intersection(prior["keys"]):
                require([j, i] in conflicts, "Unmarked shared seat")
    return {uid: token for group, row in zip(parent_cut, groups, strict=True)
            for uid, token in zip(group, row, strict=True)}


def controls(cert, old, blocks, mapping):
    loads = []
    n = old["N"]
    for mode in v1.MODES:
        original = old[mode]
        ids = expand(cert, blocks[mode], n)
        require([k for k, _ in blocks[mode]] == [k for k, _ in original["plan"]], "Control group resized")
        for (_, j), (_, path) in zip(blocks[mode], original["plan"], strict=True):
            require(bool(path) == (j is not None), "Control coverage changed")
            if path:
                selected = cert["routes"][j]
                require(selected["route_hash"] == digest(path), "Control assignment changed")
                for k, slot in zip(path, selected["keys"], strict=True):
                    require(mapping.setdefault(k, slot) == slot, "Parent course tag changed")
        loads.append(metrics(cert, ids))
    require(compare(*loads, guarded=True) == old["paired"], "Parent workload changed")
    require([mapping[k] for k in sorted(mapping)] == sorted(set(mapping.values())), "Tag ordering changed")
    return loads


def reserve(cert, measured, n, q):
    """Rebuild the common capacity ledger with one exclusive reservation per committed block."""
    ids = expand(cert, measured["blocks"], n)
    active = Counter(k for k in ids if k is not None)
    total = sum(active.values())
    routes = cert["routes"]
    require(all(natural(measured[key]) for key in ("N", "q", "K", "upper", "hard", "credits",
            "unique_numbers", "known_finals", "missing_finals", "maximum_use", "missing_labels")),
            "Nonintegral occupancy")
    upper = min(n, len(cert["principal"]) * q)
    require(measured["N"] == n and measured["q"] == q and measured["K"] == total <= upper == measured["upper"]
            and measured["hard"] == 0 and measured["credits"] == 17 * total, "Demand, credits or cut changed")
    numbers = Counter()
    cohorts = Counter()
    for j, count in active.items():
        cohorts[routes[j]["pool"]] += count
        for number in routes[j]["keys"]:
            numbers[number] += count
    require(max(numbers.values(), default=0) <= q and max(cohorts.values(), default=0) <= q
            and max(active.values(), default=0) == measured["maximum_use"]
            and len(numbers) == measured["unique_numbers"], "Capacity exceeded")
    require(not any(a in active and b in active for a, b in cert["conflicts"]), "A reservation was reused")
    known = sum(m * routes[j]["parent_finals"] for j, m in active.items())
    require(known == measured["known_finals"] and measured["missing_finals"] == 6 * total - known
            and measured["missing_labels"] <= len(numbers) and fingerprint(measured["assignment_hash"])
            and fingerprint(measured["calendar_hash"]), "Impossible support count")
    flags = {k: sum(m * routes[j]["later"][k] for j, m in active.items()) for k in SERIES}
    require(measured["p95"] == dict(**flags, event_seats_verified=None, travel_verified=None),
            "Post-study event counts changed")
    fixed = measured["held"]
    require(fixed["numbers"] == len(numbers) and fixed["modified_periods"] == fixed["added_load"] == 0
            and fixed["verified_staff"] is fixed["available_seats"] is None, "Fixed commitments changed")
    return ids


def protected(cert, starting, result, n, q, policy):
    value = result["value"]
    log = result["log"]
    ids = reserve(cert, value, n, q)
    now = metrics(cert, ids)
    require(set(now) == set(starting), "Protected person lost or swapped")
    require(all(now[i][KEYS[a]] <= v[KEYS[a]] for i, v in starting.items() for a in PROTECT[policy]),
            "Personal bound exceeded")
    require(score(now) == log["chosen_cost"] <= log["start_cost"] == score(starting),
            "Lexicographic objective changed")
    require((log["improvements"] > 0) == (score(now) < score(starting)), "Inconsistent improvement count")
    count = sum(j is not None for _, j in value["blocks"])
    expected = perm(len(cert["principal"]), count) * factorial(count)
    require(type(log["expired"]) is bool and all(natural(log[k]) for k in
            ("orders", "expected", "feasible", "improvements")) and
            log["improvements"] <= log["feasible"] <= log["orders"] <= log["expected"] == expected
            and (log["expired"] or log["orders"] == expected), "Missing block permutations")
    return now


def valid_times(rows, seconds):
    require(finite(seconds) and all(finite(r[k]) for r in rows for k in ("solve_s", "audit_s"))
            and sum(r["solve_s"] + r["audit_s"] for r in rows) <= seconds + 1e-6,
            "Incorrect timing partition")


def validate_panel(parent, panel):
    require(parent["key"] == panel["key"] and datetime.fromisoformat(panel["started"]).utcoffset() is not None,
            "Missing panel identity")
    require(finite(panel["peak_mib"]) and panel["peak_mib"] > 0 and finite(panel["elapsed"]),
            "Unknown host budget")
    cert = panel["cert"]
    mapping = validate_routes(cert, parent)
    info = panel["search"]
    require(info["status"] in ("complete", "time_limit", "memory_guard")
            and all(natural(k) for k in info["candidate_profiles"] + info["layer_sizes"])
            and len(info["candidate_profiles"]) == len(cert["principal"])
            and len(info["layer_sizes"]) == len(v1.CFG["slots"])
            and all(natural(info[s]) for s in ("date_patterns", "states", "nodes", "queries", "repeated"))
            and info["repeated"] <= info["queries"], "Bad clock search log")
    timing = panel["timing"]
    require(all(finite(timing[k]) for k in ("preparation_s", "audit_s"))
            and timing["audit_s"] <= timing["preparation_s"], "Unrecorded preparation")
    total = timing["preparation_s"]
    used = set()
    unit = None
    for prior, controls_map, entry in zip(parent["cases"], cert["controls"], panel["cells"], strict=True):
        n, q = prior["N"], prior["q"]
        first, starting = controls(cert, prior, controls_map, mapping)
        for encoded in controls_map.values():
            used.update(j for _, j in encoded if j is not None)
        if n == min(v1.CFG["cohort_sizes"]) and q == 1:
            unit = [j for j in expand(cert, controls_map["protected"], n) if j is not None]
        require(entry["N"] == n and entry["q"] == q and set(entry["policies"]) == set(POLICIES),
                "Changed intervention cohort")
        valid_times(list(entry["policies"].values()), entry["elapsed"])
        total += entry["elapsed"]
        for policy, outcome in entry["policies"].items():
            protected(cert, starting, outcome, n, q, policy)
            selected = outcome["value"]["blocks"]
            require([m for m, _ in selected] == [m for m, _ in controls_map["protected"]],
                    "Changed incumbent block sizes")
            if not outcome["log"]["improvements"]:
                require(selected == controls_map["protected"], "Lost incumbent when no improvement was made")
            used.update(j for _, j in selected if j is not None)
    c = len(cert["principal"])
    require(unit is not None and len(set(unit)) == len(unit) == c, "Bad capacity source witness")
    for n, pair in zip(v1.CFG["cohort_sizes"], panel["sensitivity"], strict=True):
        need, low, high = quotas(n, c)
        require(n == pair["N"] and pair["required"] == need and low*c < need <= high*c,
                "Uniform capacity boundary changed")
        valid_times(pair["trials"], pair["elapsed"])
        total += pair["elapsed"]
        for q, outcome in zip((low, high), pair["trials"], strict=True):
            ids = reserve(cert, outcome["value"], n, q)
            expected = [j for j in unit for _ in range(q)]
            require(ids == (expected + [None]*n)[:n], "Capacity witness changed")
    require(used == set(range(len(cert["routes"]))), "Unused or missing anonymous routes")
    require(total <= panel["elapsed"] + 1e-6, "Unreported time cost")
    return True
