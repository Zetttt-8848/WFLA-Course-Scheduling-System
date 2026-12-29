"""One fixed-clock assignment per closure and policy. No inferred classes or free seats."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from time import monotonic

from ortools.sat.python import cp_model

from .source import CFG


def usable(room):
    return (room["kind"] in {"classroom", "computer_classroom", "conference_room", "computer_seminar"}
            and room["unit"] in {"student_seats", "student_workstations", "attendee_seats",
                                "seats_excluding_presenter"}
            and not room["unit_conflict"] and room["single_value"] is not None and room["single_value"] > 0
            and (room["access"] == "flexible" or
                 (room["access"] == "specified" and (room["positions"] or 0) > 0))
            and room["board_detail"] in {"Yes", "No"} and room["projector_detail"] is not None
            and (not room["computer_places"] or room["platform"] in {"Mac", "Windows"}))


def comparable(source, target):
    """Require every positive source indication. A contradictory target cannot supply it."""
    return (usable(source) and usable(target)
            and all(source[k] == target[k] for k in ("kind", "unit", "access"))
            and target["single_value"] >= source["single_value"]
            and (target["positions"] or 0) >= (source["positions"] or 0)
            and (target["computer_places"] or 0) >= (source["computer_places"] or 0)
            and (not source["computer_places"] or target["platform"] == source["platform"])
            and (not (source["board_extra"] or source["board_detail"] == "Yes")
                 or target["board_detail"] == "Yes")
            and (not (source["projection_listed"] or source["projector_detail"])
                 or target["projector_detail"] is True))


@dataclass(frozen=True, slots=True)
class Job:
    day: str
    source: str
    start: int
    end: int
    claims: tuple
    ug: int
    options: tuple[str, ...] = ()


def fuse(day, source, blocks):
    """A bridge through a non-UG claim still joins the complete overlap component."""
    left = right = None
    group = []
    for part in sorted(blocks, key=lambda x: (x.start, x.end, x.key)):
        if group and part.start >= right:
            yield Job(day, source, left, right, tuple(sorted(b.key for b in group)), sum(b.ug for b in group))
            group.clear()
        if not group:
            left = part.start
            right = part.end
        right = max(right, part.end)
        group.append(part)
    if group:
        yield Job(day, source, left, right, tuple(sorted(b.key for b in group)), sum(b.ug for b in group))


class Calendar:
    def __init__(self, blocks, places):
        self.places = places
        book = defaultdict(list)
        self.blocked = set()
        for part in blocks:
            if not part.location:
                continue
            name = " ".join(part.location)
            if not part.timed:
                self.blocked.add(name)
                if part.ug:
                    raise ValueError("An undated undergraduate source needs an explicit denominator rule")
                continue
            for day in part.dates:
                book[day, name].append(part)
        self.holds = {k: tuple(fuse(*k, v)) for k, v in book.items()}
        self.jobs = [j for k in sorted(self.holds) for j in self.holds[k] if j.ug]
        if any(j.source not in places for j in self.jobs):
            raise ValueError("Unmapped undergraduate room")

    def instance(self, closure, through, policy):
        if policy not in CFG["policies"]:
            raise ValueError("Unknown policy")
        closed = {k for k in self.places if closure in (k, k.split()[0])}
        allowed = {
            src: tuple(dst for dst in sorted(self.places) if policy != "none"
                       and dst not in closed and src not in self.blocked and dst not in self.blocked
                       and (policy == "campus" or src.split()[0] == dst.split()[0])
                       and comparable(self.places[src], self.places[dst]))
            for src in closed
        }
        jobs = []
        for j in self.jobs:
            if j.source not in closed or not CFG["start"] <= j.day <= through:
                continue
            choices = tuple(dst for dst in allowed[j.source]
                            if all(slot.end <= j.start or j.end <= slot.start
                                   for slot in self.holds.get((j.day, dst), ())))
            jobs.append(Job(j.day, j.source, j.start, j.end, j.claims, j.ug, choices))
        return jobs


def optimize(jobs, deadline):
    """Single CP-SAT attempt. A whole bundle beats the sum of all possible crossing penalties."""
    if not jobs:
        return (), "NOT_APPLICABLE"
    if monotonic() >= deadline:
        return None, "TIMEOUT"
    if not any(j.options for j in jobs):
        return (0,) * len(jobs), "NO_EDGES"
    model = cp_model.CpModel()
    weight = 1 + sum(j.ug for j in jobs)
    choices = []
    benefit = []
    pools = defaultdict(list)
    for job in jobs:
        row = []
        for dst in job.options:
            placed = model.new_bool_var("")
            row.append(placed)
            penalty = job.ug if dst.split()[0] != job.source.split()[0] else 0
            benefit.append((weight - penalty) * placed)
            pools[job.day, dst].append((job.start, job.end, placed))
        if row:
            model.add_at_most_one(row)
        choices.append(row)
    # Per target, every conflicting pair shares a clique at the later start.
    for parts in pools.values():
        active = []
        for begin, end, var in sorted(parts, key=lambda part: part[0]):
            active = [(t, x) for t, x in active if t > begin]
            active.append((end, var))
            if len(active) > 1:
                model.add_at_most_one(x for _, x in active)
    model.maximize(sum(benefit))
    solver = cp_model.CpSolver()
    solver.parameters.random_seed = CFG["seed"]
    solver.parameters.num_search_workers = CFG["workers"]
    solver.parameters.max_memory_in_mb = CFG["memory_mib"]
    remaining = deadline - monotonic()
    if remaining <= 0:
        return None, "TIMEOUT"
    solver.parameters.max_time_in_seconds = remaining
    status = solver.solve(model)
    name = solver.status_name(status)
    if status not in (cp_model.FEASIBLE, cp_model.OPTIMAL):
        return None, name
    # Only ranks within hypothetical target lists leave this routine. No course mapping.
    ranks = tuple(next((k for k, x in enumerate(row, 1) if solver.boolean_value(x)), 0)
                  for row in choices)
    return ranks, name
