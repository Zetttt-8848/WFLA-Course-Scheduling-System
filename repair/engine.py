"""Sparse exact repair, with an independently replayable change list."""
from collections import defaultdict
from math import isfinite
from time import monotonic

from ortools.sat.python import cp_model

from .check import validate, verify

METRICS = ('retimed', 'changed', 'student_periods', 'distance')


def _used(e):
    return e['resources'] + (['room:' + e['room']] if e['room'] else [])


def _slots(e, t):
    return range(t, t + e['duration'])


def _reserve(e, busy):
    for resource in _used(e):
        busy[resource].update(_slots(e, e['start']))


def _starts(p, e, busy):
    stride = p['periods']
    unavailable = set().union(*(busy[r] for r in e['resources']))
    return [t for t in e['starts']
            if t % stride + e['duration'] <= stride
            and not any(t % stride < b < t % stride + e['duration'] for b in p['breaks'])
            and unavailable.isdisjoint(_slots(e, t))]


def _rooms(p, e):
    return [r for r in e['rooms'] if p['rooms'][r] >= e['size']]


def _failed(status, *reasons):
    return dict(status=status, metrics=None, changes=[], conflicts=list(reasons))


def _result(p, direct, hits, status, positions):
    changes = []
    totals = [0, 0, 0, 0]
    for e in p['events']:
        if e['id'] not in positions:
            continue
        t, r = positions[e['id']]
        if (t, r) == (e['start'], e['room']):
            continue
        changes.append(dict(id=e['id'], start=t, room=r, old_start=e['start'],
                            old_room=e['room'], direct=e['id'] in hits))
        totals[0] += t != e['start']
        totals[1] += 1
        totals[2] += e['size']*e['duration']
        totals[3] += abs(t-e['start'])
    report = dict(status=status, changes=changes, metrics=dict(zip(METRICS, totals)), conflicts=[])
    issues = verify(p, report, direct=direct)
    if issues:
        raise RuntimeError("复核未通过 · " + str(issues[:3]))
    return report


def _single(p, e, busy, hits, direct):
    # With only one hit, moving it alone at the original time attains
    # every lower bound. A compulsory time change permits the same shortcut.
    time_required = e['start'] not in _starts(p, e, busy)
    alone = defaultdict(set, {r: set(ts) for r, ts in busy.items()})
    for other in p['events']:
        if other['id'] != e['id']:
            _reserve(other, alone)
    for t in sorted(_starts(p, e, alone), key=lambda x: (abs(x-e['start']), x)):
        if t != e['start'] and not (direct or time_required):
            break  # a room chain could preserve the time
        for r in sorted(_rooms(p, e), key=lambda x: (x != e['room'], x)):
            if alone['room:'+r].isdisjoint(_slots(e, t)):
                return _result(p, direct, hits, 'OPTIMAL', {e['id']: (t, r)})
    if direct:
        return _failed('INFEASIBLE', f"{e['id']} 在其他课次不动时没有合法位置。")


def _component(p, hits, direct):
    # Days linked by allowed starts can interact. Other connected components
    # are feasible at zero cost, so an optimum never needs to disturb them.
    if direct:
        return hits
    periods = p['periods']
    days = {e['id']: {t // periods for t in e['starts']} for e in p['events'] if not e['locked']}
    affected = set().union(*(days[i] for i in hits))
    while True:
        n = len(affected)
        for domain in days.values():
            if not domain.isdisjoint(affected):
                affected.update(domain)
        if n == len(affected):
            return {key for key, domain in days.items() if not domain.isdisjoint(affected)}


def _objectives(expressions, upper):
    # Mixed radix exactly encodes lexicographic priority. Split large
    # objectives into proven stages before any integer precision risk.
    current = None
    bound = 0
    for term, limit in zip(expressions, upper):
        if current is not None and (bound + 1)*(limit + 1) > 2**49:
            yield current
            current, bound = None, 0
        current = term if current is None else current*(limit+1) + term
        bound = bound*(limit+1) + limit
    yield current


def _complete_rooms(p, events, starts, busy):
    """Complete a time-only lower bound without displacing additional events.

    First-fit is only a witness test. Failure falls back to the full model.
    """
    taken = defaultdict(set, {r: set(slots) for r, slots in busy.items() if r.startswith('room:')})
    result = {}
    for e in events:
        if starts[e['id']] == e['start']:
            taken['room:'+e['room']].update(_slots(e, e['start']))
    for e in sorted(events, key=lambda item: len(item['rooms'])):
        t = starts[e['id']]
        if t == e['start']:
            continue
        for r in sorted(_rooms(p, e), key=lambda r: (r != e['room'], r)):
            if taken['room:'+r].isdisjoint(_slots(e, t)):
                taken['room:'+r].update(_slots(e, t))
                result[e['id']] = t, r
                break
        else:
            return None
    return result


def optimize(p, *, direct, seconds):
    if type(direct) is not bool or type(seconds) not in (float, int) or not 0 <= seconds <= 600 or not isfinite(seconds):
        raise ValueError('求解时限须为 0 至 600 秒，direct 须为布尔值')
    validate(p)
    busy = defaultdict(set)
    for ban in p['outages']:
        busy[ban['resource']].add(ban['slot'])
    affected = [e for e in p['events'] if any(not busy[r].isdisjoint(_slots(e, e['start']))
                                                for r in _used(e))]
    hits = {e['id'] for e in affected}
    locked = [f"{e['id']} 为固定或冻结课次，停用与原位置重叠。" for e in affected if e['locked']]
    if locked:
        return _failed('INFEASIBLE', *locked)
    if not hits:
        return _result(p, direct, hits, 'OPTIMAL', {})
    if not seconds:
        return _failed('UNKNOWN', '求解时限为零，未搜索。')
    for ban in p['blocked']:
        busy[ban['resource']].add(ban['slot'])
    if len(hits) == 1:
        quick = _single(p, affected[0], busy, hits, direct)
        if quick:
            return quick

    movable = _component(p, hits, direct)
    for e in p['events']:
        if e['id'] not in movable:
            _reserve(e, busy)
    events = [e for e in p['events'] if e['id'] in movable]
    # For staffing disruptions try a relaxation first. Each feasible time
    # assignment lower-bounds room-aware cost when room changes are free.
    # Only a completed witness with the SAME cost may inherit optimality.
    budget = seconds
    if len(events) >= 30 and all(not b['resource'].startswith('room:') for b in p['outages']):
        start_clock = monotonic()
        answer = _model(p, events, busy, hits, direct, min(0.5, seconds/4), relaxed=True)
        if answer and answer['status'] in ('OPTIMAL', 'INFEASIBLE'):
            return answer
        budget = max(0.001, seconds - (monotonic()-start_clock))
    return _model(p, events, busy, hits, direct, budget, relaxed=False)


def _model(p, events, busy, hits, direct, seconds, *, relaxed):
    model = cp_model.CpModel()
    staff = defaultdict(list)
    room_intervals = defaultdict(list)
    positions = {}
    costs = [[] for _ in METRICS]
    upper = [0]*4
    for e in events:
        key = e['id']
        times = _starts(p, e, busy)
        if not times:
            return _failed('INFEASIBLE', f'{key} 在允许时段内没有避开禁排和固定安排的连续时间。')
        rooms = [r for r in _rooms(p, e)
                 if any(busy['room:'+r].isdisjoint(_slots(e, t)) for t in times)]
        if not rooms:
            return _failed('INFEASIBLE', f'{key} 找不到整段可用且符合容量、授权要求的教室。')
        # Factor the choices: one time and one room for the entire interval.
        # This uses |starts| + |rooms| decisions instead of their product.
        when = {t: model.new_bool_var('') for t in times}
        model.add_exactly_one(when.values())
        start = model.new_int_var(min(times), max(times), '')
        model.add(start == sum(t*b for t, b in when.items()))
        for t, bit in when.items():
            for u in _slots(e, t):
                for r in e['resources']:
                    staff[r, u].append(bit)
        where = {} if relaxed else {r: model.new_bool_var('') for r in rooms}
        if where:
            model.add_exactly_one(where.values())
        for r, bit in where.items():
            interval = model.new_optional_fixed_size_interval_var(start, e['duration'], bit, '')
            room_intervals[r].append(interval)
        positions[key] = start, where
        different_time = 1 - when.get(e['start'], 0)
        different_room = 0 if relaxed else 1 - where.get(e['room'], 0)
        changed = model.new_bool_var('')
        model.add(changed >= different_time)
        model.add(changed >= different_room)
        model.add(changed <= different_time + different_room)
        if key not in hits:
            model.add_hint(changed, 0)
        mass = e['size'] * e['duration']
        costs[0].append(different_time)
        costs[1].append(changed)
        costs[2].append(changed * mass)
        costs[3].extend(abs(t-e['start'])*b for t, b in when.items())
        upper[0] += 1
        upper[1] += 1
        upper[2] += mass
        upper[3] += max(abs(t-e['start']) for t in times)
    seen = set()
    for bits in staff.values():
        if len(bits) < 2:
            continue
        group = tuple(b.index for b in bits)
        if group not in seen:
            model.add_at_most_one(bits)
            seen.add(group)
    for r, intervals in room_intervals.items():
        intervals.extend(model.new_fixed_size_interval_var(u, 1, '') for u in sorted(busy['room:'+r]))
        model.add_no_overlap(intervals)

    solver = cp_model.CpSolver()
    solver.parameters.num_search_workers = 1
    solver.parameters.random_seed = 0
    deadline = monotonic() + seconds
    incumbent = None
    for objective in _objectives([sum(x) for x in costs], upper):
        model.minimize(objective)
        solver.parameters.max_time_in_seconds = max(0.0, deadline - monotonic())
        status = solver.solve(model)
        if status == cp_model.MODEL_INVALID:
            raise ValueError('模型超出求解器可表示范围 · ' + model.validate())
        if status == cp_model.INFEASIBLE:
            return _failed('INFEASIBLE', '允许范围内多项资源约束无法同时满足。请核对停用、可用房间与冻结范围。')
        if status == cp_model.UNKNOWN:
            if relaxed:
                return None
            if incumbent is None:
                return _failed('UNKNOWN', '搜索到时，尚未找到可复核方案，未证明无解。')
            return _result(p, direct, hits, 'FEASIBLE', incumbent)
        if relaxed:
            if status != cp_model.OPTIMAL:
                return None
            times = {k: solver.value(t) for k, (t, _) in positions.items()}
        else:
            incumbent = {k: (solver.value(t), next(r for r, bit in where.items() if solver.value(bit)))
                         for k, (t, where) in positions.items()}
        if status != cp_model.OPTIMAL:
            return _result(p, direct, hits, 'FEASIBLE', incumbent)
        model.add(objective == solver.value(objective))
    if relaxed:
        incumbent = _complete_rooms(p, events, times, busy)
        if incumbent is None:
            return None
    return _result(p, direct, hits, 'OPTIMAL', incumbent)
