"""Integral clock multiplicities, physical seat flows and independently priced upper candidates."""

from __future__ import annotations

from collections import defaultdict
from fractions import Fraction
from functools import reduce
from math import gcd, lcm
from time import monotonic

from . import PLAN, require


class Residual:
    """The active cells each have a full fixed block and one q-seat previous first service."""

    def __init__(self, data, book, tier):
        self.data = data
        self.tier = tier
        self.resources = book["resources"]
        self.which = defaultdict(set)
        for i, resource in enumerate(self.resources):
            for k in resource:
                self.which[k].add(i)
        frozen = {u for i in data.fixed(tier) for u in data.route[i]}
        locked = {item for chose in frozen for item in self.which[chose]}
        self.available = {group[0]: tuple(k for k in group if self.which[k].isdisjoint(locked))
                          for group in book["classes"]}
        self.head = {k: group[0] for group in book["classes"] for k in group}
        require(frozen <= set(self.head), "Missing frozen registration")
        self.new = []
        self.old = []
        self.people = len(data.supplied) if tier == "protected" else 0
        self.original = data.route[data.supplied[0]]
        self.initial = tuple(self.head[v] for v in self.original)
        before = data.before[data.supplied[0]]
        for path, score in book["profiles"]:
            if not all(self.available[h] for h in path):
                continue
            self.new.append(tuple(path))
            if self.people and all(v <= b for v, b in zip(score, before, strict=True)):
                self.old.append(tuple(path))
        require(not self.people or self.initial in self.old, "Missing protected bound witness")
        self.active = sorted({v for path in self.new for v in path})

    def common(self):
        """Price each seat resource present under EVERY protected alternative at one."""
        if not self.people or not self.old:
            return {}
        forced = {h: set.intersection(*(self.which[k] for k in self.available[h])) for h in self.active}
        required = set.intersection(*(set.union(*(forced[h] for h in path)) for path in self.old))
        return {j: 1 for j in sorted(required)}

    def score(self, prices):
        cost = {h: min(sum(prices.get(i, 0) for i in self.which[k]) for k in self.available[h])
                for h in self.active}
        def minimum(rows):
            return min((sum(cost[h] for h in path) for path in rows), default=0)
        a, b = minimum(self.old), minimum(self.new)
        stock = self.data.q * sum(prices.values())
        upper = self.data.additional
        if not self.new:
            upper = 0
        elif b:
            upper = min(upper, (stock-self.people*a)//b)
        require(upper >= 0, "Price contradicts retained service")
        return dict(upper=upper, old_floor=a, new_floor=b, stock=stock,
                    prices=[[i, w] for i, w in sorted(prices.items()) if w],
                    new_profiles=len(self.new), protected_profiles=len(self.old))

    def direct(self):
        require(self.tier == "locked", "Incorrect direct tier")
        out = list(self.data.route)
        if self.new:
            choice = tuple(self.available[h][0] for h in self.new[0])
            for position in self.data.wait[:self.data.additional]:
                out[position] = choice
        return out

    def balance(self, variable, add):
        """Users of a clock class choose any of its concrete variants within the same seat ledger."""
        d = self.data
        old = [variable(d.q) for _ in self.old]
        new = [variable(d.additional) for _ in self.new]
        add(sum(old) == self.people)
        add(sum(new) <= d.additional)
        needed = defaultdict(list)
        for profiles, counts in ((self.old, old), (self.new, new)):
            for choices, amount in zip(profiles, counts, strict=True):
                for h in choices:
                    needed[h].append(amount)
        allocations = {}
        for h in self.active:
            assignments = []
            for k in self.available[h]:
                assignments.append(variable(d.q))
                allocations[k] = assignments[-1]
            add(sum(assignments) == sum(needed[h]))
        constraints = {}
        for i, row in enumerate(self.resources):
            consuming = [allocations[k] for k in row if k in allocations]
            if consuming:
                constraints[i] = add(sum(consuming) <= d.q)
        return old, new, allocations, constraints

    def disaggregate(self, old, new, y, saved):
        out = list(self.data.route)
        variables = dict(y)
        left = list(old)
        left[self.old.index(self.initial)] -= saved
        for k in self.original:
            variables[k] -= saved
        require(min(variables.values()) >= 0 and min(left) >= 0, "Fictitious unchanged placement")
        stock = {h: [k for k in reversed(self.available[h]) for _ in range(variables[k])] for h in self.active}
        for indices, options, counts in ((self.data.supplied[saved:], self.old, left),
                                         (self.data.wait[:sum(new)], self.new, new)):
            plans = [p for p, count in zip(options, counts, strict=True) for _ in range(count)]
            for i, path in zip(indices, plans, strict=True):
                out[i] = tuple(stock[k].pop() for k in path)
        require(not any(stock.values()), "Leftover registration flow")
        return out

    def improve(self, deadline):
        from ortools.sat.python import cp_model

        m = cp_model.CpModel()
        old, new, stock, _ = self.balance(lambda cap: m.new_int_var(0, cap, ""), m.add)
        saved = m.new_int_var(0, self.people, "")
        m.add(saved <= old[self.old.index(self.initial)])
        for v in self.original:
            m.add(saved <= stock[v])
        m.maximize((self.people+1)*sum(new) + saved)
        solver = cp_model.CpSolver()
        solver.parameters.random_seed = PLAN["seed"]
        solver.parameters.num_search_workers = PLAN["workers"]
        solver.parameters.max_memory_in_mb = PLAN["memory_mib"]
        limit = min(PLAN["solve_s"], deadline-monotonic())
        if limit <= 0:
            return None, "TIMEOUT"
        solver.parameters.max_time_in_seconds = limit
        status = solver.solve(m)
        name = solver.status_name(status)
        if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            out = self.disaggregate([solver.value(v) for v in old], [solver.value(v) for v in new],
                                    {k: solver.value(x) for k, x in stock.items()}, solver.value(saved))
            return out, name
        require(status not in (cp_model.MODEL_INVALID, cp_model.INFEASIBLE), "Known incumbent contradicted")
        return None, name

    def relaxed(self, deadline):
        from ortools.linear_solver import pywraplp

        program = pywraplp.Solver.CreateSolver("GLOP")
        if program is None:
            return {}, "UNAVAILABLE"
        # Number capacity is explicit in the priceable rows. Artificially tighter variable
        # upper bounds could conceal prices needed for the certificate.
        def make(_):
            return program.NumVar(0, program.infinity(), "")

        _, new, _, constraints = self.balance(make, program.Add)
        program.Maximize(sum(new))
        limit = min(PLAN["lp_s"], deadline-monotonic())
        if limit < 0.001:
            return {}, "TIMEOUT"
        program.SetTimeLimit(int(1000*limit))
        status = program.Solve()
        if status != program.OPTIMAL:
            return {}, "UNRESOLVED"
        hints = {j: v.dual_value() for j, v in constraints.items() if v.dual_value() > 1e-9}
        rational = {j: Fraction(v).limit_denominator(10000) for j, v in hints.items()}
        scale = lcm(*(x.denominator for x in rational.values()))
        values = ({j: round(x*10**7) for j, x in hints.items()} if scale > 10**9 else
                  {j: int(v * scale) for j, v in rational.items()})
        common = reduce(gcd, values.values(), 0) or 1
        return {j: n // common for j, n in values.items() if n}, "PRICES_ONLY"


def solve(data, menu, tier, fallback, deadline):
    """Only an independently checkable integer bound can close a gap."""
    log = dict(cp="NOT_NEEDED", lp="NOT_NEEDED")
    if not data.additional:
        return list(data.route), None, log
    problem = Residual(data, menu, tier)
    if tier == "locked":
        return problem.direct(), problem.score({}), log
    result = fallback
    proof = problem.score(problem.common())

    def extra(plan):
        return sum(bool(plan[j]) for j in data.wait)

    if extra(result) < proof["upper"]:
        candidate, log["cp"] = problem.improve(deadline)
        if candidate is not None and extra(candidate) > extra(result):
            result = candidate
    if extra(result) < proof["upper"]:
        prices, log["lp"] = problem.relaxed(deadline)
        alternative = problem.score(prices)
        if alternative["upper"] < proof["upper"]:
            proof = alternative
    require(extra(result) <= proof["upper"], "Independent price bound below a construction")
    return result, proof, log
