"""Integral occupancy with two separately protected groups and a third group of first services."""

from __future__ import annotations

from collections import defaultdict
from fractions import Fraction
from functools import reduce
from math import gcd, lcm
from time import monotonic

from . import PLAN, require


class Network:
    def __init__(self, data, menu):
        self.q = data.q
        self.data = data
        self.people = (data.permanent, data.supplied, data.wait)
        require(len(self.people[0]) == len(self.people[1]) == self.q and 0 < data.additional <= self.q,
                "Population changed")
        self.choices = {v[0]: tuple(v) for v in menu["classes"]}
        self.head = {k: h for h, choices in self.choices.items() for k in choices}
        self.claims = menu["resources"]
        self.incidence = defaultdict(set)
        for index, group in enumerate(self.claims):
            for k in group:
                self.incidence[k].add(index)
        self.origin = [data.route[block[0]] for block in self.people[:2]]
        self.code = [tuple(self.head[x] for x in route) for route in self.origin]
        self.paths = []
        for j, positions in enumerate(self.people):
            guard = data.before[positions[0]] if j < 2 else None
            routes = [tuple(path) for path, load in menu["profiles"] if guard is None or
                      all(a <= b for a, b in zip(load, guard, strict=True))]
            if j < 2:
                require(self.code[j] in routes and all(data.route[i] == self.origin[j] for i in positions),
                        "Missing uniform initial choice")
            self.paths.append(routes)

    def unavoidable(self):
        """Intersect physical options within a slot, then legal whole patterns within a group."""
        shared = {h: set.intersection(*(self.incidence[k] for k in ids)) for h, ids in self.choices.items()}
        groups = []
        for alternatives in self.paths[:2]:
            common = set.intersection(*(set.union(*(shared[h] for h in choice)) for choice in alternatives))
            groups.append(sorted(common))
        require(set(groups[0]).isdisjoint(groups[1]), "Known attachments exhaust an identical claim twice")
        return {i: 1 for group in groups for i in group}

    def evaluate(self, prices):
        minimum = {h: min(sum(prices.get(j, 0) for j in self.incidence[k]) for k in us)
                   for h, us in self.choices.items()}
        floors = [min(sum(minimum[k] for k in path) for path in paths) for paths in self.paths]
        stock = self.q*sum(prices.values())
        residual = stock - self.q*sum(floors[:2])
        require(residual >= 0, "Original protected proposals contradict the upper bound")
        cost = floors[2]
        extra = min(self.data.additional, residual // cost) if cost else self.data.additional
        return dict(upper=extra, prices=[[j, n] for j, n in sorted(prices.items()) if n],
                    floors=floors, stock=stock, support=list(map(len, self.paths)))

    def model(self, variable, add):
        groups = []
        flows = []
        all_loads = defaultdict(list)
        for group, schedules in enumerate(self.paths):
            count = [variable() for _ in schedules]
            groups.append(count)
            if group != 2:
                add(sum(count) == self.q)
            else:
                add(sum(count) <= self.data.additional)
            used = defaultdict(list)
            for plan, n in zip(schedules, count, strict=True):
                for key in plan:
                    used[key].append(n)
            stock = {}
            for key, demand in used.items():
                tokens = self.choices[key]
                for uid in tokens:
                    amount = variable()
                    stock[uid] = amount
                    all_loads[uid].append(amount)
                add(sum(stock[uid] for uid in tokens) == sum(demand))
            flows.append(stock)
        cuts = []
        for resource in self.claims:
            participants = [v for k in resource for v in all_loads[k]]
            require(bool(participants), "Unexpected empty resource")
            cuts.append(add(sum(participants) <= self.q))
        return groups, flows, cuts

    def expand(self, multiplicities, usages, kept):
        proposal = list(self.data.route)
        for j, positions in enumerate(self.people):
            counts = list(multiplicities[j])
            allocated = dict(usages[j])
            if j < 2:
                counts[self.paths[j].index(self.code[j])] -= kept[j]
                for key in self.origin[j]:
                    allocated[key] -= kept[j]
                active = positions[kept[j]:]
            else:
                active = positions[:sum(counts)]
            require(min(allocated.values()) >= 0 and min(counts) >= 0, "Overstated unchanged placements")
            available = defaultdict(list)
            for key in sorted(allocated, reverse=True):
                available[self.head[key]].extend([key]*allocated[key])
            plans = [path for path, n in zip(self.paths[j], counts, strict=True) for _ in range(n)]
            for index, path in zip(active, plans, strict=True):
                proposal[index] = tuple(available[h].pop() for h in path)
            require(not any(available.values()), "Unreconciled seat allocations")
        return proposal

    def integral(self, deadline):
        from ortools.sat.python import cp_model

        model = cp_model.CpModel()
        def number():
            return model.new_int_var(0, self.q, "")
        groups, seat, _ = self.model(number, model.add)
        unchanged = []
        stable_numbers = []
        for j, roster in enumerate(self.origin):
            count = number()
            unchanged.append(count)
            model.add(count <= groups[j][self.paths[j].index(self.code[j])])
            for k in roster:
                model.add(count <= seat[j][k])
                stable_numbers.append(seat[j][k])
        # At most 12q individual number matches across the two old groups.
        level = (sum(groups[2])*(self.q+1)+unchanged[0])*(self.q+1)+unchanged[1]
        model.maximize((12*self.q+1)*level + sum(stable_numbers))
        solver = cp_model.CpSolver()
        solver.parameters.num_search_workers = PLAN["workers"]
        solver.parameters.random_seed = PLAN["seed"]
        solver.parameters.max_memory_in_mb = PLAN["memory_mib"]
        limit = min(PLAN["solve_s"], deadline-monotonic())
        if limit <= 0:
            return None, "TIMEOUT"
        solver.parameters.max_time_in_seconds = limit
        status = solver.solve(model)
        message = solver.status_name(status)
        if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            return self.expand([[solver.value(v) for v in row] for row in groups],
                               [{k: solver.value(v) for k, v in vals.items()} for vals in seat],
                               [solver.value(v) for v in unchanged]), message
        require(status not in (cp_model.INFEASIBLE, cp_model.MODEL_INVALID), "Old assignment contradicted")
        return None, message

    def linear(self, deadline):
        from ortools.linear_solver import pywraplp

        model = pywraplp.Solver.CreateSolver("GLOP")
        if model is None:
            return {}, "UNAVAILABLE"
        x, _, cuts = self.model(lambda: model.NumVar(0, model.infinity(), ""), model.Add)
        model.Maximize(sum(x[2]))
        remaining = min(PLAN["lp_s"], deadline-monotonic())
        if remaining < 0.001:
            return {}, "TIMEOUT"
        model.SetTimeLimit(int(remaining*1000))
        status = model.Solve()
        if status != model.OPTIMAL:
            return {}, "UNRESOLVED"
        estimates = {i: c.dual_value() for i, c in enumerate(cuts) if c.dual_value() > 1e-9}
        fractions = {i: Fraction(v).limit_denominator(10000) for i, v in estimates.items()}
        scale = lcm(*(v.denominator for v in fractions.values()))
        prices = ({i: int(v*scale) for i, v in fractions.items()} if scale <= 10**9 else
                  {i: round(v*10**7) for i, v in estimates.items()})
        common = reduce(gcd, prices.values(), 0) or 1
        return {i: n//common for i, n in prices.items() if n}, "PRICES_ONLY"


def run(data, menu, deadline):
    log = dict(cp="NOT_NEEDED", lp="NOT_NEEDED")
    if not data.additional:
        return data.route, None, log
    problem = Network(data, menu)
    initial = problem.evaluate(problem.unavoidable())
    proof = dict(initial=initial, selected=initial)
    if not initial["upper"]:
        return data.route, proof, log
    proposal, log["cp"] = problem.integral(deadline)
    extra = sum(bool(proposal[j]) for j in data.wait) if proposal is not None else 0
    if extra < initial["upper"]:
        weights, log["lp"] = problem.linear(deadline)
        improved = problem.evaluate(weights)
        if improved["upper"] < initial["upper"]:
            proof["selected"] = improved
    require(extra <= proof["selected"]["upper"], "Placement exceeds integer price certificate")
    return proposal if extra else data.route, proof, log
