"""Generate both unrestricted and edit-limited solutions from the same placement menu."""
from __future__ import annotations

from collections import defaultdict
from itertools import combinations, product

from ortools.sat.python import cp_model

from ..campus.protocol import digest
from ..campus.schema import check
from ..relief.planner import clash, groups, options, resources

# Each place can hold at most 110 people, 22 changes or 121 people above threshold.
# The positive radices exceed the full range of the next objective, including zero.
BASES = (111,111,23,23,122)


def value(vector):
    score = vector[0]
    for base, term in zip(BASES, vector[1:], strict=True):
        score = score*base + term
    return score


def pressure(model, cols, active):
    """At least two high-intensity class meetings on one day, counted once per person."""
    dates = defaultdict(list)
    for x in cols:
        for d, *_ in x.times:
            dates[d].append(active[x.number])
    crowded = []
    for choices in dates.values():
        if len(choices) < 2:
            continue
        flag = model.new_bool_var("")
        model.add(sum(choices) >= 2).only_enforce_if(flag)
        model.add(sum(choices) <= 1).only_enforce_if(flag.Not())
        crowded.append(flag)
    out = model.new_bool_var("")
    if crowded:
        model.add_max_equality(out,crowded)
    else:
        model.add(out == 0)
    return out


def both(model, a, b):
    out = model.new_bool_var("")
    model.add_min_equality(out, [a,b])
    return out


def solve(state, *, capped, seconds=7):
    doc, initial = state["changed"], state["normal"]
    cohorts = groups(state)
    cols = options(doc)
    dates, _ = resources(doc,cols,cohorts)
    check(len(doc["sections"]) <= 22 and len(doc["students"]) <= 110 and 2 <= len(doc["teachers"]) <= 11
          and all(s["intensity"] == 4 for s in doc["sections"]), "Wrong objective range")
    model = cp_model.CpModel()
    choices = [model.new_bool_var("") for _ in cols]
    teachers = defaultdict(list)
    by = defaultdict(list)
    for x in cols:
        by[x.section].append(x)
        teachers[x.teacher].append(x)
    for x, y in combinations(cols, 2):
        if x.section == y.section:
            continue
        if ((x.room == y.room and clash(x,y)) or
                (x.teacher == y.teacher and clash(x,y,doc["travel"]))):
            model.add(choices[x.number] + choices[y.number] <= 1)
    edits = []
    opened = {}
    for sec in doc["sections"]:
        sid = sec["id"]
        yes = opened[sid] = model.new_bool_var("")
        model.add(yes == sum(choices[x.number] for x in by[sid]))
        if sid in initial["open"]:
            kept = sum(choices[x.number] for x in by[sid] if x.option == initial["open"][sid])
            edits.append(1-kept)
        else:
            edits.append(yes)
    if capped:
        model.add(sum(edits) <= state["ceiling"])
    load = []
    for teacher in doc["teachers"]:
        t = teacher["id"]
        available = teachers[t]
        old = doc["history"]["teacher_usage"].get(t, dict(minutes=0,sections=[]))
        model.add(old["minutes"] + sum(60 * len(x.times) * choices[x.number] for x in available)
                  <= teacher["max_minutes"])
        model.add(len(old["sections"]) + sum(choices[x.number] for x in available if x.section not in old["sections"])
                  <= teacher["max_sections"])
        for day in dates:
            model.add(sum(60 * choices[x.number] for x in available for d,*_ in x.times if d == day)
                      <= teacher["max_daily"])
        load.append(pressure(model, available, choices))
    good, repaired, total, unused = [], [], [], []
    complete = []
    for group in cohorts:
        serve = model.new_bool_var("")
        complete.append(serve)
        h,l = group.lecture, group.lab
        if h not in opened or l not in opened:
            check(group.added and h not in opened and l not in opened, "Partial catalog not registered")
            model.add(serve == 0)
            continue
        count = len(group.ids)
        for sid in (h,l):
            check(all(x.seats >= count for x in by[sid]), "This search needs intact indivisible groups")
            model.add(serve <= opened[sid])
            model.add(count*serve <= sum(x.seats * choices[x.number] for x in by[sid]))
            unused.append(opened[sid]-serve)
        for a,b in product(by[h],by[l]):
            if clash(a,b,doc["travel"]):
                model.add(choices[a.number]+choices[b.number]+serve <= 2)
        many = pressure(model,by[h]+by[l],choices)
        load.append(count * both(model,serve,many))
        total.append(count*serve)
        if not group.added:
            (good if group.ids[0] in state["intact"] else repaired).append(count*serve)
    score = [sum(good),sum(repaired),sum(total),-sum(edits),-sum(unused),-sum(load)]
    model.maximize(value(score))
    solver = cp_model.CpSolver()
    solver.parameters.num_search_workers = 1
    solver.parameters.random_seed = 260901
    solver.parameters.max_time_in_seconds = seconds
    solver.parameters.max_memory_in_mb = 768
    status = solver.solve(model)
    details = dict(status=solver.status_name(status), seconds=seconds, runtime=solver.wall_time,
                   branches=solver.num_branches, conflicts=solver.num_conflicts, placements=len(cols),
                   variables=len(model.proto.variables), constraints=len(model.proto.constraints))
    if status not in (cp_model.FEASIBLE, cp_model.OPTIMAL):
        return dict(**details, chosen=None)
    vector = [int(solver.value(x)) if not isinstance(x,int) else x for x in score]
    plan = dict(input_hash=digest(doc), open={}, assignments={p["id"]:{} for p in doc["students"]})
    for x in cols:
        if solver.value(choices[x.number]):
            plan["open"][x.section] = x.option
    for cohort,flag in zip(cohorts,complete,strict=True):
        if solver.value(flag):
            for uid in cohort.ids:
                plan["assignments"][uid] = {"R1":[dict(course=cohort.course,
                                                        sections=[cohort.lecture,cohort.lab])]}
    check(solver.objective_value == value(vector), "Objective decoding error")
    return dict(**details, score=vector, objective=value(vector), upper=solver.best_objective_bound,
                chosen=dict(plan=plan,score=vector[:5]))
