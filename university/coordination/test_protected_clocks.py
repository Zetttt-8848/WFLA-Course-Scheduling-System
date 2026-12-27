"""Dated individual burden safeguards checked against independent raw timetables."""
from copy import deepcopy

import pytest

from ..campus import metrics
from ..campus.audit import audit
from ..campus.schema import Invalid
from . import protected_clocks as solver, protected_clocks_audit as check, protected_clocks_cases as examples


@pytest.fixture(scope="module")
def cases():
    return {v["name"]: v for v in examples.exhaustive()}


def test_all_scopes_and_primary_guards(cases):
    assert list(cases) == list(examples.MICRO)
    assert cases["adjacency"]["delta"]["adjacent_high"] == -4
    assert cases["long_break"]["delta"]["long_gaps"] == -2
    assert cases["early"]["delta"]["early"] == -4
    assert all(v["pass_95"] is None and v["protected"] > 0 for v in cases.values())


def test_simultaneous_room_movement(cases):
    assert cases["room_chain"]["selected"] == {"X": "new", "Y": "new"}
    assert cases["room_chain"]["delta"]["edits"] == 2
    assert cases["single_move_blocked"]["delta"]["edits"] == 0


def test_guarded_or_unavailable_alternatives(cases):
    for name in ("locked", "teacher_window", "student_absence", "change_date", "change_duration",
                 "change_room", "change_capacity", "unchanged_peak", "travel", "meal"):
        assert cases[name]["delta"]["edits"] == 0, name


def test_time_and_component_limits():
    doc, source = examples.miniature("room_chain")
    original = audit(doc, source)
    with pytest.raises(TimeoutError):
        solver.solve(doc, source, original, seconds=0)
    for config in (dict(component_limit=1), dict(day_limit=1)):
        plan, proof, _ = solver.solve(doc, source, original, **config)
        assert proof["restricted"] and plan == source
        assert not proof["changes"] and not proof["delta"]["edits"]


def test_unknown_workload_and_tampering():
    doc, source = examples.miniature("early")
    original = audit(doc, source)
    before = metrics.measure(doc, original, daily=True)
    plan, evidence, _ = solver.solve(doc, source, original)
    result, _ = check.evaluate(doc, source, original, before, plan, evidence)
    for group in check.ROLES:
        comparison = result["comparison"][group]
        assert not comparison["daily_guard"]["worse"]
        for metric in ("prep_minutes", "grading_minutes", "homework_minutes", "prep_window_min"):
            x = comparison["paired"][metric]
            assert x["before"]["mean"] is x["after"]["mean"] is x["improved"] is x["worse"] is None
    assert not result["comparison"]["both_primary_improved"]
    forged = deepcopy(evidence)
    forged["delta"]["early"] -= 1
    with pytest.raises(Invalid):
        check.evaluate(doc, source, original, before, plan, forged)
    after = metrics.measure(doc, audit(doc, plan), daily=True)
    after["student"]["people"]["P"]["homework_minutes"] = 0
    with pytest.raises(Invalid):
        check.changes(before, after)
    changed = deepcopy(plan)
    changed["assignments"]["P"] = {}
    with pytest.raises(Invalid):
        check.evaluate(doc, source, original, before, changed, evidence)
