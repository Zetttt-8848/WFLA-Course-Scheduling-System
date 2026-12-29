"""Replay the population, both personal comparisons, and recovery cuts from ordinal blocks."""

from __future__ import annotations

from collections import Counter
from datetime import datetime
from math import factorial, perm

from ....berkeley.econ_check import compare
from ..review import expand, fingerprint, metrics, natural, reserve, validate_routes
from .. import finite
from . import STAGES, PENDING, complies, require
from .rules import impact
from .tickets import validate as validate_tickets


def ceiling(counts, n_pools, quota):
    """Relax every collision except shared lecture pools. Check all subsets, including empty."""
    require(type(n_pools) is int and 0 < n_pools <= 12 and type(quota) is int and quota >= 0,
            "Bad pool bound")
    require(all(type(mask) is int and 0 <= mask < (1 << n_pools) and type(count) is int and count > 0
                for mask, count in counts.items()), "Invalid pool support")
    worst = 0
    cut = 0
    for s in range(1 << n_pools):
        mass = sum(m for mask, m in counts.items() if mask & ~s == 0)
        excess = mass - quota*s.bit_count()
        if excess > worst:
            worst, cut = excess, s
    return dict(upper=sum(counts.values())-worst, mask=cut, excluded=worst)


def certificate(prior, profile, index):
    lookup = {tuple(row["pair"]): row for row in profile["support"]}
    n = prior["cells"][index]["N"]
    q = prior["cells"][index]["q"]
    old = prior["cells"][index]["policies"]["all"]["value"]["blocks"]
    first = prior["cert"]["controls"][index]["first"]
    applicant = []
    for (size, current), (m, origin) in zip(old, first, strict=True):
        require(size == m and (current is None) == (origin is None), "Changed incumbent coverage")
        applicant.extend([None if current is None else lookup[current, origin]]*size)
    require(len(applicant) == n, "Incomplete request cohort")
    return applicant, n, q


def bound_table(applicant, pools, q):
    table = {}
    for version in ("relaxed", "restricted"):
        for i, label in enumerate(("retained", "both")):
            counts = Counter(a[version][i] for a in applicant if a)
            table[version + "_" + label] = ceiling(counts, pools, q)
    return table


def ticket_population(applicant):
    return Counter(v["event"]["mask"] for v in applicant if v and v["event"] is not None)


def compare_stage(cert, applicant, trial):
    n = len(applicant)
    baseline = [a["pair"][0] if a else None for a in applicant]
    earlier = [a["pair"][1] if a else None for a in applicant]
    after = expand(cert, trial["blocks"], n)
    impacted = {i for i, a in enumerate(applicant) if a and a["flags"]}
    unaffected = {i for i, a in enumerate(applicant) if a and not a["flags"]}
    previously_empty = {i for i, a in enumerate(applicant) if a is None}
    complete = {i for i, j in enumerate(after) if j is not None}
    switched = {i for i in complete if baseline[i] is not None and baseline[i] != after[i]}
    records = cert["routes"]
    alternate = alternate_met = changes = extra_gaps = total_gaps = 0
    for i in complete - previously_empty:
        new = records[after[i]]
        old = records[baseline[i]]
        first = records[earlier[i]]
        changes += sum(x != y for x, y in zip(new["keys"], old["keys"], strict=True))
        require(complies(new["metrics"], old["metrics"]), "Existing workload protection broken")
        pool = 1 << new["pool"]
        require(applicant[i]["restricted"][0] & pool, "Missing primary support")
        if complies(new["metrics"], first["metrics"]):
            require(applicant[i]["restricted"][1] & pool, "Missing two-baseline support")
            alternate += 1
            alternate_met += int(i in impacted)
        total_gaps += new["metrics"][0]
        extra_gaps += max(0, new["metrics"][0] - first["metrics"][0])
    primary = {tuple(records[v]["metrics"][-2:]) for v in baseline if v is not None}
    for i in previously_empty & complete:
        require(len(primary) == 1 and tuple(records[after[i]]["metrics"][-2:]) in primary,
                "Unserved cohort primary protections lost")
    lost = len(unaffected - complete)
    require(lost == 0, "Previously unaffected person newly unserved")
    healed = len(impacted & complete)
    swept = len(switched & unaffected)
    return dict(affected=len(impacted), unaffected=len(unaffected), recovered=healed, unresolved=len(impacted)-healed,
                historically_unserved=len(previously_empty), first_service=len(previously_empty & complete),
                affected_switched=len(switched & impacted), unrelated_changed=swept, newly_unserved=lost,
                held_over=len(complete - previously_empty), both=alternate, affected_both=alternate_met,
                switched_registrations=changes, long_excess=extra_gaps,
                vector=[len(impacted)-healed, -alternate, swept, changes, extra_gaps, total_gaps])


def paired(cert, applicant, measured):
    after = metrics(cert, expand(cert, measured["blocks"], len(applicant)))
    return {mode: compare(metrics(cert, [x["pair"][i] if x else None for x in applicant]), after)
            for i, mode in enumerate(("all", "first"))}


def trace(cert, info, entry, verification):
    """The counterfactual controls must be computed on exactly the same original positions."""
    n, q = entry["N"], entry["q"]
    prior = [a["pair"][0] if a else None for a in info]
    totals = len(cert["principal"])
    groups = []
    last = None
    for i, row in enumerate(prior):
        if row is not None and row != last:
            groups.append(i)
            last = row
    local = sum(bool(info[i]["flags"]) for i in groups)
    orders = dict(freeze=0, ugs=factorial(local), reselect=perm(totals, len(groups))*factorial(len(groups)),
                  residual=factorial(totals) if None in prior else 0)
    bounds = bound_table(info, totals, q)
    require(entry["ceilings"] == bounds, "Wrong pool bound")
    require(len(info) == n and set(entry["stages"]) == set(STAGES), "Outcome set changed")
    validate_tickets(ticket_population(info), entry["ticket"])
    previous = None
    prior_value = None
    for stage in STAGES:
        row = entry["stages"][stage]
        v = row["witness"]
        assigned = reserve(cert, v, n, q)
        detail = compare_stage(cert, info, v)
        require(detail == row["result"], "Recovery or displacement counts differ")
        require(detail["held_over"] <= bounds["restricted_retained"]["upper"]
                and detail["both"] <= bounds["restricted_both"]["upper"], "Cut contradicted")
        require(detail["held_over"] + detail["first_service"] == v["K"], "Cohort total differs")
        for i, (a, k) in enumerate(zip(info, assigned, strict=True)):
            if k is not None:
                require(not verification[k], "A held route was released")
            if not a:
                require(stage == "residual" or k is None, "A new assignment masked a missed recovery")
                continue
            if i and prior[i-1] == prior[i]:
                require(assigned[i-1] == k, "Incumbent block split")
            if stage == "freeze":
                require(k == (None if a["flags"] else prior[i]), "Incorrect disruption control")
            if stage == "ugs" and k is not None:
                require(cert["routes"][k]["keys"][:-1] == cert["routes"][prior[i]]["keys"][:-1],
                        "Local repair changed non-UGS choices")
                require(a["flags"] or k == prior[i], "Local repair disturbed unaffected assignment")
            if stage == "residual":
                require(k == previous[i], "Residual allocation displaced an incumbent")
        if prior_value is not None:
            require(detail["vector"] <= prior_value, "Protected fallback lost")
        prior_value, previous = detail["vector"], assigned
        log = row["log"]
        require(finite(row["solve_s"]) and finite(row["audit_s"]) and type(log["expired"]) is bool
                and 0 <= log["orders"] <= orders[stage] and (log["expired"] or log["orders"] == orders[stage]),
                "Unaccounted orders or time")
        if stage in ("ugs", "reselect"):
            require(log["choice"] == detail["vector"] and 0 <= log["accepted"] <= log["orders"],
                    "Optimizer differs from ordinal recount")
    require(finite(entry["elapsed"]) and finite(entry["ticket_s"]) and
            sum(s["solve_s"] + s["audit_s"] for s in entry["stages"].values()) + entry["ticket_s"]
            <= entry["elapsed"] + 1e-6, "Cohort budget mismatch")


def validate(parent, prior, panel):
    require(parent["key"] == prior["key"] == panel["key"] and
            datetime.fromisoformat(panel["started"]).utcoffset() is not None, "Missing cohort identifier")
    cert = panel["cert"]
    routes = cert["routes"]
    controls = prior["cert"]["routes"]
    profile = panel["evidence"]
    require(routes[:len(controls)] == controls and cert["controls"] == prior["cert"]["controls"]
            and cert["principal"] == prior["cert"]["principal"], "Original assignments changed")
    validate_routes(cert, parent)
    require(len(routes) == len(panel["pending"]), "Missing eligibility screen")
    exclusions = dict(profile["listed"])
    require(len(exclusions) == len(profile["listed"]) and profile["listed"] == sorted(profile["listed"])
            and all(natural(k) and k < cert["number_count"] and v and v == sorted(set(v))
                    and set(v) <= set(PENDING[:-1]) for k, v in exclusions.items()), "Invalid hold register")
    for detail, labels in zip(routes, panel["pending"], strict=True):
        tags = {tag for u in detail["keys"] for tag in exclusions.get(u, ())}
        if detail["later"]["p99_final_clash"]:
            tags.add("p99_clash")
        require(labels == sorted(tags) == impact(detail, "p92_unresolved" in tags), "Known duty ignored")
    confirmed = set()
    count = len(cert["principal"])
    for scope in ("relaxed", "restricted"):
        sizes = profile[scope + "_profiles"]
        require(fingerprint(profile[scope + "_hash"]) and len(sizes) == count and all(map(natural, sizes)),
                "Invalid single-person clock report")
    require(sorted(profile["relaxed_profiles"]) == sorted(prior["search"]["candidate_profiles"]),
            "Parent clock universe changed")
    for pair in profile["support"]:
        old, first = pair["pair"]
        require((old, first) not in confirmed and pair["flags"] == panel["pending"][old], "Wrong support key")
        confirmed.add((old, first))
        for scope in ("relaxed", "restricted"):
            basic, strict = pair[scope]
            require(natural(basic) and natural(strict) and basic < 1 << count and strict & basic == strict,
                    "Bad support relationship")
            require(all(size or not (basic & 1 << j) for j, size in enumerate(profile[scope + "_profiles"])),
                    "Empty lecture group with a proposed route")
        require(all(a & b == a for a, b in zip(pair["restricted"], pair["relaxed"], strict=True)),
                "Restriction created an option")
        event = pair["event"]
        require((event is not None) == ("p95_ticket" in pair["flags"]), "Unrecorded ticket")
        if event is not None:
            require(event["mask"] & event["conflict"] == 0 and event["mask"] | event["conflict"] == event["eligible"]
                    and (event["adjacent"] | event["overlap"]) & ~event["conflict"] == 0
                    and type(event["weekend"]) is bool and event["weekend"] == (event["eligible"] == 0)
                    and 0 <= event["eligible"] < 16 and event["protected"] == 0
                    and event["outside_floor"] == (60 if event["mask"] else None), "Invalid ticket screen")
    used = set()
    for i, (entry, old) in enumerate(zip(panel["cells"], prior["cells"], strict=True)):
        applicants, n, q = certificate(prior, profile, i)
        require(entry["N"] == n == old["N"] and entry["q"] == q == old["q"], "Demand or budget changed")
        trace(cert, applicants, entry, panel["pending"])
        used.update(tuple(row["pair"]) for row in applicants if row)
    require(used == confirmed, "Missing or extra support groups")
    require(all(finite(panel[k]) for k in ("preparation_s", "oracle_s", "elapsed", "peak_mib"))
            and panel["peak_mib"] > 0 and panel["elapsed"] + 1e-6 >= panel["preparation_s"] + panel["oracle_s"]
            + sum(v["elapsed"] for v in panel["cells"]), "Incomplete timing record")
    return True
