"""Recover room domains and dual bounds from the independent, dated interval sweep."""
from __future__ import annotations

from collections import defaultdict, deque
from fractions import Fraction
from functools import lru_cache
from itertools import combinations
from math import ceil

from .audit import _intersects, _occupy, require


def first_free(choices, neighbors):
    """Independently find the first deficient prefix with breadth-first matching."""
    occupied = {}
    for i, choice in enumerate(choices):
        queue = deque([choice])
        parent = {choice:None}
        while queue:
            room = queue.popleft()
            spare = None
            for rival in sorted(neighbors.get(room, ())):
                if rival not in occupied:
                    spare = rival
                    break
                second = occupied[rival]
                if second not in parent:
                    parent[second] = (room, rival)
                    queue.append(second)
            if spare is not None:
                while True:
                    occupied[spare] = room
                    if parent[room] is None:
                        break
                    room, spare = parent[room]
                break
        else:
            # The reached prefix subset has fewer possible blockers than rooms.
            blockers = set().union(*(neighbors.get(t, ()) for t in parent))
            require(len(blockers) < len(parent), "Missing Hall witness")
            return choices[:i+1]
    return choices


def domains(options, simultaneous, prices):
    """Start from raw room eligibility. No optimizer-produced arc list is consumed."""
    menu = {k:sorted(rooms,key=lambda t:(prices[k,t],t)) for k,rooms in options.items() if rooms}
    rounds = 0
    while True:
        users = defaultdict(list)
        for k in menu:
            for t in menu[k]:
                users[t].append(k)
        neighbors = {k:defaultdict(set) for k in menu}
        pairs = defaultdict(set)
        for t, blocks in users.items():
            for a,b in combinations(sorted(blocks), 2):
                if simultaneous(a,b):
                    neighbors[a][t].add(b)
                    neighbors[b][t].add(a)
                    pairs[a,b].add(t)
        updated = {k:first_free(choices,neighbors[k]) for k,choices in menu.items()}
        if menu == updated:
            break
        menu = updated
        rounds += 1

    # Use union-find rather than the optimizer's graph traversal.
    roots = {k:k for k in menu}
    def root(x):
        while roots[x] != x:
            roots[x] = roots[roots[x]]
            x = roots[x]
        return x
    for a,b in pairs:
        roots[root(a)] = root(b)
    groups = defaultdict(list)
    for k in sorted(menu):
        groups[root(k)].append(k)
    components = sorted(groups.values(),key=lambda x:(len(x),x[0]))
    reduction = dict(initial=sum(map(len,options.values())), retained=sum(map(len,menu.values())),
                     passes=rounds, components=len(components),
                     singletons=sum(len(group) == 1 for group in components))
    return menu, pairs, components, reduction


def _independent_price(offers, objective, overlap, proposal, mandatory, target):
    """Re-evaluate the witness in rational units without the search or its bound code."""
    require(type(proposal) is dict and set(proposal) == {"fees","price"} and
            type(proposal["fees"]) is list and type(proposal["price"]) is int,
            "Expected rational dual certificate")
    scale = 1_000_000_000_000
    rate = Fraction(proposal["price"], scale)
    require(target is not None or rate == 0, "No fixed gain for this price")
    total = 0 if target is None else rate * target[1]
    penalties = defaultdict(int)
    for row in proposal["fees"]:
        require(isinstance(row, list) and len(row) == 3, "Bad exclusion")
        t, members, units = row
        require(type(units) is int and units > 0 and type(members) is list and
                2 <= len(set(members)) == len(members), "Invalid exclusion weight")
        weight = Fraction(units, scale)
        for i, k in enumerate(members):
            require(t in offers.get(k, ()) and all(overlap(k, j) for j in members[:i]),
                    "Cannot exclude simultaneous uses")
            penalties[k,t] += weight
        total -= weight
    for k, rooms in offers.items():
        value = min(objective[k,t] + penalties.get((k,t),0) for t in rooms)
        if target is not None:
            value -= rate * target[0][k]
        if mandatory or value < 0:
            total += value
    return ceil(total)


def _phase(phase, offers, objective, selected, overlap, *, mandatory=False, target=None):
    """Return whether exact rationality proves this optimum, irrespective of solver flags."""
    require(isinstance(phase, dict), "Missing optimization stage")
    lower = _independent_price(offers, objective, overlap, phase["receipt"], mandatory, target)
    actual = sum(objective[k,t] for k,t in selected.items())
    require(type(phase["value"]) is int and type(phase["lower"]) is int and
            lower == phase["lower"] <= phase["value"] == actual, "Invalid primal-dual interval")
    exact = lower == actual
    solver = phase["integer"]["status"] == "OPTIMAL"
    require(phase["dual_exact"] is exact and phase["proved"] is (solver or exact),
            "Unsubstantiated proof label")
    return exact, actual - lower


def verify_case(options, prices, benefit, overlap, solution):
    menu, pairs, components, reduction = domains(options, overlap, prices)
    require(solution["reduction"] == reduction and solution["conflicts"] == len(pairs),
            "Reduced domain does not agree with interval replay")
    moves = solution["mapping"]
    require(all(t in menu.get(k, ()) for k,t in moves.items()), "Use of a pruned room")
    seen = defaultdict(list)
    for k,t in moves.items():
        require(not any(overlap(a,k) for a in seen[t]), "Overlapping replacement")
        seen[t].append(k)
    expected = []
    for group in components:
        if len(group) == 1:
            k, = group
            require(moves.get(k) == menu[k][0], "Independent block not minimized")
        else:
            expected.append(group)

    require(len(expected) == len(solution["stages"]), "Missing component")
    exact, opt, gaps = True, True, []
    coverage, coverage_proved = True, True
    for group, log in zip(expected, solution["stages"], strict=True):
        choices = {k:menu[k] for k in group}
        assigned = {k:moves[k] for k in group if k in moves}
        conflicts = sum(len(v) for (a,_),v in pairs.items() if a in choices)
        require((log["start"],log["size"],log["conflicts"]) == (group[0],len(group),conflicts),
                "Mismatched component")
        second = 1 + sum(benefit[k][1] for k in group)
        gain = {k:benefit[k][0]*second + benefit[k][1] for k in group}
        full = len(assigned) == len(choices)
        cov = log["coverage"]
        if cov is None:
            require(full, "Assumed complete coverage without a full assignment")
        else:
            objective = {(k,t):-gain[k] for k in group for t in choices[k]}
            caught, d = _phase(cov,choices,objective,assigned,overlap)
            coverage = coverage and caught
            coverage_proved = coverage_proved and cov["proved"]
            exact = exact and caught
            opt = opt and cov["proved"]
            if not caught:
                gaps.append([group[0], "coverage", d])
            if not cov["proved"]:
                require(log["movement"] is None, "Changed priority before proving coverage")
                continue
        coefficient = 1 + sum(max(prices[k,t][1] for t in choices[k]) for k in group)
        costs = {(k,t):prices[k,t][0]*coefficient + prices[k,t][1] for k in group for t in choices[k]}
        target = None if full else (gain,sum(gain[k] for k in assigned))
        caught, d = _phase(log["movement"], choices, costs, assigned, overlap,
                           mandatory=full, target=target)
        exact = exact and caught
        opt = opt and log["movement"]["proved"]
        if not caught:
            gaps.append([group[0], "movement", d])
    require(solution["certified"] is exact and solution["coverage_proved"] is coverage_proved and
            solution["status"] == ("DIRECT" if not pairs else "OPTIMAL" if opt else "INCUMBENT"),
            "Proof totals changed")
    return dict(coverage_exact=coverage, all_exact=exact, unresolved=gaps)


def review(checker, name, mode, solution):
    source = checker.options(checker.closures()[name], mode)
    prices, booked = {}, {}
    for k, targets in source.items():
        if not targets:
            continue
        origin = checker.rooms[checker.where[k]]
        times = {}
        _occupy(times, checker.windows[k])
        booked[k] = times
        for t in targets:
            dst = checker.rooms[t]
            prices[k,t] = (int(origin["building"] != dst["building"]), dst["capacity"] - origin["capacity"])
    @lru_cache(maxsize=None)
    def overlap(k,j):
        return _intersects(booked[k], checker.windows[j])
    return verify_case(source,prices,checker.benefit,overlap,solution)
