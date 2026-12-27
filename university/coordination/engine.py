"""Joint campus timetabling using the original campus-1 resource formulation."""
from __future__ import annotations

from collections import defaultdict
from time import monotonic

from ortools.sat.python import cp_model

from ..campus.choices import Instance
from ..campus.flow import Compiler
from ..campus.protocol import digest, SPEC
from ..campus.schema import Invalid
from ..campus.solver import _resource_constraints, _seats
from .allocation import fairness, limits, partitions, register


class Joint:
    def __init__(self, inst, log, start, preserve, affected, partial, expand, change_ceiling,
                 max_routes):
        self.inst, self.start, self.log = inst, start, log
        self.model = model = cp_model.CpModel()
        self.opened = opened = {k: model.new_bool_var("placed") for k in inst.placements}
        self.blocks, self.counts = [], defaultdict(list)
        self.input_hash = digest(inst.raw)
        _resource_constraints(model, inst, opened)
        permits = opened
        if inst.equivalents:
            permits = {k: sum(opened[x] for x in group) for k, group in inst.equivalents.items()}
        usage = defaultdict(list)
        builder = Compiler(inst, model, permits, usage, max_routes)
        full, graduate, required, preferred, victims, entrants, moves = ([] for _ in range(7))
        for cells in partitions(inst, preserve, affected, expand):
            ids = [uid for members in cells.values() for uid in members]
            uid = ids[0]
            graph = builder.compile(ids, must_complete=uid in preserve, partial=partial)
            self.blocks.append(register(model, graph, cells, ids, self.counts))
            k = sum(graph.complete)
            full.append(k)
            if inst.people[uid].get("graduating"):
                graduate.append(k)
            if uid in affected:
                victims.append(k)
            if uid in inst.new_entries:
                entrants.append(k)
            required.extend(graph.required)
            preferred.extend(graph.preferred)
            moves.extend(graph.changes)
        _seats(model, inst, opened, usage)
        self.primary = []
        total = sum(full)
        if change_ceiling is not None:
            edits = self._edits()
            # Preserve a best safe witness even if the joint threshold is
            # impossible. A plan above the ceiling never earns a recovery pass.
            met = model.new_bool_var("joint recovery")
            n = len(inst.people)
            model.add(100 * total >= SPEC["goal"][0] * n).only_enforce_if(met)
            model.add(100 * sum(victims) >= SPEC["recovery_min_percent"] *
                      len(affected)).only_enforce_if(met)
            model.add(edits <= change_ceiling).only_enforce_if(met)
            if inst.new_entries:
                model.add(100 * sum(entrants) >= SPEC["goal"][0] *
                          len(inst.new_entries)).only_enforce_if(met)
            self.primary.append(("service_then_full_students", -((n + 1) * met + total)))
        else:
            self.primary.append(("full_students", -total))
        for label, terms in (("recovered", victims), ("incoming_full_students", entrants),
                             ("graduating", graduate), ("mandatory_units", required)):
            if terms:
                self.primary.append((label, -sum(terms)))
        if inst.before:
            self.primary.extend([("section_changes", self._edits()),
                                 ("student_changes", sum(moves))])
        if "seat_expansion" in inst.raw:
            self.primary.append(("extra_authorized_seats", inst.expense))
        self.secondary = []
        if preferred:
            self.secondary.append(("preferred_units", -sum(preferred)))
        self.secondary.extend([("open_count", sum(opened.values())),
                               ("capacity", sum(x.seats * opened[x.key]
                                                for x in inst.placements.values()))])
        path_count = sum(block.graph.paths for block in self.blocks)
        log.update(groups=len(self.blocks), cells=sum(len(b.lots) for b in self.blocks),
                   options=len(opened), routes=path_count if path_count < 1 << 53 else None,
                   path_count_bits=path_count.bit_length(), flow_arcs=builder.arcs,
                   individual_bounds=limits(self.counts), excluded_options=dict(inst.excluded),
                   flow_nodes=sum(b.graph.nodes for b in self.blocks),
                   max_flow_width=max((b.graph.width for b in self.blocks), default=0),
                   build_s=monotonic() - start)

    def _edits(self):
        old = self.inst.before["open"]
        return sum(1 - self.opened.get((sid, old[sid]), 0) if sid in old else
                   sum(self.opened[x.key] for x in self.inst.by_section[sid])
                   for sid in self.inst.sections)

    def stages(self):
        yield from self.primary
        yield from fairness(self.model, self.counts, self.log, self.inst.check_time)
        yield from self.secondary

    def capture(self, solver):
        self.inst.check_time()
        opened = {sid: oid for (sid, oid), v in self.opened.items() if solver.value(v)}
        assignments, winners = {}, set()
        for block in self.blocks:
            assignments.update(block.decode(solver, winners))
        if assignments.keys() != self.inst.people.keys():
            raise Invalid("Incomplete assignment ledger")
        plan = dict(input_hash=self.input_hash, open=opened, assignments=assignments)
        expected = digest(sorted(winners))
        self.inst.check_time()
        self.log.update(plan=plan, completion_hash=expected, candidate_s=monotonic() - self.start,
                        status="FEASIBLE")


class First(cp_model.CpSolverSolutionCallback):
    """Retain a valid incumbent before long optimization phases."""
    def __init__(self, problem):
        super().__init__()
        self.problem = problem

    def on_solution_callback(self):
        if self.problem.log["plan"] is None:
            try:
                self.problem.capture(self)
            except TimeoutError:
                self.stop_search()


def solve(doc, *, mode="fair_flow", seconds=20, seed=260901, workers=1, memory_mib=768,
          before=None, fixed=None, locked_people=(), preserve=(), affected=(), expand=False,
          max_routes=120000, partial=True, change_ceiling=None, retain=True, entrant_target=()):
    """Return a campus.runner-compatible raw log. Use execute() for audited results.

    A lower-level before argument is a change-cost anchor, as in campus.solve.
    Use repair() for a verified immutable incumbent and incident protections.
    """
    if mode != "fair_flow" or type(workers) is not int or workers != 1:
        raise Invalid("Coordination requires one worker and mode=fair_flow")
    if change_ceiling is not None and (before is None or type(change_ceiling) is not int
                                       or change_ceiling < 0):
        raise Invalid("Require an incumbent and nonnegative integer edit ceiling")
    start = monotonic()
    deadline = start + seconds
    locked, keep, victims = map(set, (locked_people, preserve, affected))
    entrants = set(entrant_target)
    log = dict(mode=mode, engine="coordination-development-1", seed=seed, workers=workers,
               seconds=seconds, memory_mib=memory_mib, stages=[], candidate_s=None, plan=None,
               status="UNKNOWN", complete_search=False, change_ceiling=change_ceiling,
               entrant_target=len(entrants),
               scope="restricted" if (fixed or keep or locked or not partial) else "joint")
    try:
        inst = Instance(doc, before=before, fixed=fixed, locked_people=locked, deadline=deadline)
        if ((locked | keep | victims) - inst.people.keys() or set(fixed or {}) - inst.sections.keys()
                or locked and (not before or not locked <= before["assignments"].keys())):
            raise Invalid("Unknown or invalid repair scope")
        if entrants:
            if (not before or change_ceiling is None or not doc.get("incident")
                    or entrants != inst.people.keys() - before["assignments"].keys()):
                raise Invalid("Require all new requests in the frozen incident")
            inst.new_entries = entrants
        job = Joint(inst, log, start, keep, victims, partial, expand, change_ceiling, max_routes)
        model = job.model
        for name, objective in job.stages():
            inst.check_time()
            if type(objective) is int and log["plan"] is not None:
                log["stages"].append(dict(name=name, status="CONSTANT", value=objective))
                continue
            model.minimize(objective)
            engine = cp_model.CpSolver()
            engine.parameters.num_search_workers = workers
            engine.parameters.random_seed = seed
            engine.parameters.max_memory_in_mb = memory_mib
            margin = min(seconds * .05, .25)
            engine.parameters.max_time_in_seconds = max(.001, deadline - monotonic() - margin)
            callback = First(job) if retain and log["plan"] is None else None
            result = engine.solve(model, callback)
            phase = dict(name=name, status=engine.status_name(result), seconds=engine.wall_time,
                         branches=engine.num_branches, conflicts=engine.num_conflicts)
            log["stages"].append(phase)
            if result == cp_model.MODEL_INVALID:
                raise Invalid(model.validate() or engine.response_stats())
            if result not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
                if result == cp_model.INFEASIBLE and log["plan"] is not None:
                    raise Invalid("Inconsistent constraints after pinning an optimum")
                if log["plan"] is None:
                    log["status"] = phase["status"]
                break
            phase.update(value=engine.value(objective), bound=engine.best_objective_bound)
            job.capture(engine)
            if result != cp_model.OPTIMAL:
                break
            model.add(objective == phase["value"])
            model.clear_hints()
            for index in range(len(model.proto.variables)):
                var = model.get_int_var_from_proto_index(index)
                model.add_hint(var, engine.value(var))
        else:
            log.update(status="OPTIMAL", complete_search=True)
    except TimeoutError as error:
        log.update(status="FEASIBLE" if log["plan"] is not None else "UNKNOWN",
                   limit_reason=str(error))
    log["runtime_s"] = monotonic() - start
    return log
