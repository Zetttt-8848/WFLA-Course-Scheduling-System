"""Small enumeration unrelated to any private assignment files."""
from copy import deepcopy
from itertools import product
from random import Random

import pytest

from .fixed_rooms import construct
from .pressure import Period, layers
from .reserve_plan import propose, kit
from .reserve_check import verify, replay


def instance(items):
    groups, _ = layers(items)
    graph = construct(items, groups)
    actual = [dict(begin=p.start, end=p.end, dates=list(p.dates), amount=p.seats, source={i})
              for i, p in enumerate(items)]
    return graph, groups, actual


def test_two_ineligible_at_a_time_and_overcount():
    items = [Period(((i, 0),), 40, 10, 20, ("2026-09-01", "2026-09-04")) for i in range(21)]
    graph, groups, actual = instance(items)
    prior = [f"lost-{i}" for i in range(len(items))]
    local = [None]*len(prior)
    outputs, logs = propose(graph, groups, [], prior, local)
    score = verify(actual, [], prior, local, outputs, logs)
    for k, bound in (("95", 20), ("100", 21)):
        case = score["targets"][k]
        assert case["exact"] and case["proof"]["lower"] == bound == case["additional_rooms"]
    first = outputs["95"]["proof"][0]
    twice = [first, first]
    cert = replay(actual, {i:set() for i in range(21)}, twice, 1)
    assert cert["overcount"] > 0 and cert["lower"] <= 20
    for changes in (dict(deficit=33), dict(minute=20), dict(ids=first["ids"]*2),
                    dict(day="2026-12-30"), dict(weight=0)):
        with pytest.raises(ValueError):
            replay(actual, {i:set() for i in range(21)}, [first | changes], 1)


def test_no_instantaneous_shortcut_and_no_unrelated_displacement():
    # The triangle occurs on three dates. Two extra rooms suffice at every
    # instant in isolation, but three are needed for constant room assignments.
    days = ["2026-09-01", "2026-09-02", "2026-09-03"]
    items = [Period(((i, 0),), 20, 8, 12, tuple(d for d in days if d != day))
             for i, day in enumerate(days)]
    items += [Period(((3, 0),), 20, 8, 10, (days[0],)), Period(((4, 0),), 40, 14, 18, (days[2],))]
    graph, groups, actual = instance(items)
    prior = ["A", "B", "C", "D", None]
    local = [None, None, None, "D", None]
    rooms = [{"room_id":"D", "capacity":20}]
    # D can take the first, not the other two. It is already in local.
    local[0] = "D"
    outputs, logs = propose(graph, groups, rooms, prior, local)
    s = verify(actual, rooms, prior, local, outputs, logs)
    assert s["targets"]["95"]["additional_rooms"] == 2
    for i, value in ((3, None), (4, "D"), (0, "A"), (1, "D"), (2, kit(2)[0])):
        bad = deepcopy(outputs)
        if i == 2:
            value = bad["95"]["plan"][1]
        bad["95"]["plan"][i] = value
        with pytest.raises(ValueError):
            verify(actual, rooms, prior, local, bad, logs)
    graph, groups, actual = instance(items[:3])
    outputs, logs = propose(graph, groups, [], prior[:3], [None]*3)
    s = verify(actual, [], prior[:3], [None]*3, outputs, logs)
    case = s["targets"]["100"]
    assert case["proof"]["lower"] == 2 and case["additional_rooms"] == 3
    assert not case["exact"]  # An unsat search is not a saved Hall certificate.


def exhaustive(items, capacities):
    n = len(items)
    for extra in range(n+1):
        limits = capacities + [460]*extra
        allowed = [[j for j, value in enumerate(limits) if value >= p.seats] for p in items]
        for x in product(*allowed):
            if not any(x[i] == x[j] and p.start < q.end and p.end > q.start and set(p.dates) & set(q.dates)
                       for i, p in enumerate(items) for j, q in enumerate(items[:i])):
                return extra
    raise AssertionError("No fallback")


def test_bounds_bracket_small_exhaustive_optima():
    rng = Random(26)
    for _ in range(24):
        n = rng.randrange(2, 6)
        capacities = [rng.choice([10, 20, 30]) for _ in range(rng.randrange(3))]
        rooms = [dict(room_id=str(k), capacity=v) for k, v in enumerate(capacities)]
        days = ["2026-09-01", "2026-09-03", "2026-09-08"]
        items = []
        for i in range(n):
            t = rng.randrange(6)
            items.append(Period(((i, 0),), rng.randint(1, 4)*10, t, t + rng.randrange(1, 4),
                                tuple(sorted(rng.sample(days, rng.randint(1, 3))))))
        graph, groups, actual = instance(items)
        prior = [f"lost-{i}" for i in range(n)]
        local = [None]*n
        answer, log = propose(graph, groups, rooms, prior, local)
        s = verify(actual, rooms, prior, local, answer, log)
        optimum = exhaustive(items, capacities)
        for case in s["targets"].values():
            assert case["proof"]["lower"] <= optimum == case["additional_rooms"]
            assert case["exact"] is (optimum == case["proof"]["lower"])
