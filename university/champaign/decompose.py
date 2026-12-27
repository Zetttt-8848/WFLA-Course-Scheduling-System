"""Lossless pruning and exact decomposition for fixed-time room reassignments.

A neighbor can exclude at most one preferred room. If all preferred rooms
cannot be matched to distinct potential blockers, a better choice is free
under *every* feasible placement of those neighbors. This is a local
dominance proof. It never creates supply or removes a scheduling request.
"""
from __future__ import annotations
from collections import defaultdict
from time import monotonic
from ortools.sat.python import cp_model

from .calendar import minutes
from .move import _edges, choices, cost, value, TIME, SEED
from .audit import require


def prefix(rooms, rivals):
    """Incremental augmenting paths. Return at first deficient prefix, inclusive."""
    matched = {}
    def augment(t, seen):
        for neighbor in sorted(rivals.get(t, ())):
            if neighbor in seen:
                continue
            seen.add(neighbor)
            if neighbor not in matched or augment(matched[neighbor], seen):
                matched[neighbor] = t
                return True
        return False
    for j, room in enumerate(rooms, 1):
        if not augment(room, set()):
            return rooms[:j]
    return rooms


def reduced(campus, offers):
    order = {k:sorted(vals,key=lambda t:(cost(campus,k,t),t))
             for k,vals in offers.items() if vals}
    before = sum(map(len,order.values()))
    # Every pass uses the current full graph, never the schedule from a previous run.
    rounds = 0
    while True:
        rivals = defaultdict(lambda: defaultdict(set))
        pairs = list(_edges(campus,order))
        for a,b,common in pairs:
            for t in common:
                rivals[a][t].add(b)
                rivals[b][t].add(a)
        new = {k:prefix(v,rivals[k]) for k,v in order.items()}
        if all(len(v)==len(new[k]) for k,v in order.items()):
            return order,pairs,dict(passes=rounds, initial=before,
                                    retained=sum(map(len,order.values())))
        order = new
        rounds += 1


def components(options, edges):
    adj = defaultdict(set)
    for a,b,_ in edges:
        adj[a].add(b)
        adj[b].add(a)
    todo = set(options)
    pieces = []
    for k in sorted(options):
        if k not in todo:
            continue
        todo.remove(k)
        stack, component = [k], []
        while stack:
            key = stack.pop()
            component.append(key)
            for t in sorted(adj[key]):
                if t in todo:
                    todo.remove(t)
                    stack.append(t)
        pieces.append(sorted(component))
    return sorted(pieces,key=lambda c:(len(c),c[0]))


def quality(campus, plan):
    u, all_m, b, e = value(campus,plan)
    return u, all_m, -b, -e


def seed_plan(campus, group, opts):
    reserved = defaultdict(int)
    fixed = {}
    rank = lambda k:(len(opts[k]), -minutes(campus.bundles[k].ug),
                     -minutes(campus.bundles[k].bits), k)
    for k in sorted(group, key=rank):
        block = campus.bundles[k].bits
        for t in opts[k]:
            if not reserved[t] & block:
                reserved[t] |= block
                fixed[k] = t
                break
    return fixed


def _solve_component(campus, group, opts, pairs, deadline):
    incumbent = seed_plan(campus,group,opts)
    log = dict(start=group[0],size=len(group),phases=[],coverage_optimal=False,optimal=False)
    def solved():
        log.update(coverage_optimal=True,optimal=True)
        return incumbent, log
    if len(incumbent)==len(group):
        log["coverage_optimal"] = True
        if all(cost(campus,k,incumbent[k])==cost(campus,k,opts[k][0]) for k in group):
            return solved()
    if monotonic()>=deadline:
        return incumbent,log

    keys = set(group)
    model = cp_model.CpModel()
    variables = {(k,t):model.new_bool_var("") for k in group for t in opts[k]}
    accepted = {}
    for k in group:
        accepted[k] = model.new_bool_var("")
        model.add(sum(variables[k,t] for t in opts[k])==accepted[k])
        if log["coverage_optimal"]:
            model.add(accepted[k]==1)
    for a,b,common in pairs:
        if a in keys:
            require(b in keys,"Contested room across partitions")
            for t in common:
                model.add_at_most_one([variables[a,t],variables[b,t]])
    # Within each pair, one minute on the earlier objective strictly
    # outweighs every possible gain on the later, using integer arithmetic.
    limit = sum(minutes(campus.bundles[k].bits) for k in group)
    coverage = {k:minutes(campus.bundles[k].ug)*(limit+1)+minutes(campus.bundles[k].bits)
                for k in group}
    require(sum(coverage.values())<2**52,"Coverage needs separate integer stages")
    excess = sum(max(cost(campus,k,t)[1] for t in opts[k]) for k in group)
    penalty = {(k,t):cost(campus,k,t)[0]*(excess+1)+cost(campus,k,t)[1] for k,t in variables}
    require(sum(penalty.values())<2**52,"Penalty needs separate integer stages")

    for phase in (["movement"] if log["coverage_optimal"] else ["coverage","movement"]):
        if monotonic()>=deadline:
            return incumbent, log
        model.clear_hints()
        for (k,t), var in variables.items():
            model.add_hint(var,int(incumbent.get(k)==t))
        for k in group:
            model.add_hint(accepted[k],int(k in incumbent))
        if phase=="coverage":
            objective = sum(coverage[k]*v for k,v in accepted.items())
            model.maximize(objective)
        else:
            objective = sum(penalty[k,t]*v for (k,t),v in variables.items())
            model.minimize(objective)
        engine = cp_model.CpSolver()
        engine.parameters.num_search_workers = 1
        engine.parameters.random_seed = SEED
        remaining = deadline-monotonic()
        if remaining<=0:
            return incumbent, log
        engine.parameters.max_time_in_seconds = remaining
        state = engine.solve(model)
        require(state not in (cp_model.MODEL_INVALID,cp_model.INFEASIBLE),"Rejected known witness")
        record = dict(phase=phase,status=engine.status_name(state),bound=engine.best_objective_bound)
        log["phases"].append(record)
        if state not in (cp_model.FEASIBLE,cp_model.OPTIMAL):
            return incumbent,log
        trial = {k:t for (k,t),var in variables.items() if engine.value(var)}
        record["value"] = engine.value(objective)
        if quality(campus,trial)>=quality(campus,incumbent):
            incumbent = trial
        if state!=cp_model.OPTIMAL:
            return incumbent,log
        if phase=="coverage":
            require(sum(coverage[k] for k in incumbent)==record["value"],"Lost a better coverage")
            model.add(objective==record["value"])
            log["coverage_optimal"] = True
        else:
            require(sum(penalty[k,t] for k,t in incumbent.items())==record["value"],"Lost a lower cost")
    return solved()


def solve(campus, options, deadline):
    reduced_opts, pairs, reduction = reduced(campus,options)
    groups = components(reduced_opts,pairs)
    moves, records = {}, []
    singles = 0
    for group in groups:
        if len(group)==1:
            k, = group
            moves[k] = reduced_opts[k][0]
            singles += 1
            continue
        selected,record = _solve_component(campus,group,reduced_opts,pairs,deadline)
        moves.update(selected)
        records.append(record)
    reduction.update(singletons=singles,components=len(groups))
    status = ("DIRECT" if not pairs else "OPTIMAL" if all(r["optimal"] for r in records)
              else "INCUMBENT")
    return dict(mapping=dict(sorted(moves.items())),status=status,stages=records,
                conflicts=len(pairs),reduction=reduction,objectives=value(campus,moves),
                coverage_proved=all(r["coverage_optimal"] for r in records))


def schedule(campus,available,event,mode):
    start = monotonic()
    options = choices(campus,available,event,mode)
    result = solve(campus,options,start+TIME-.45)
    result.update(mode=mode,search_seconds=round(monotonic()-start,6))
    return result
