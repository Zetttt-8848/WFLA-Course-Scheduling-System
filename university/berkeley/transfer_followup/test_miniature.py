"""A miniature scored allocation using only invented participants and clocks."""
from __future__ import annotations

from dataclasses import replace
from types import SimpleNamespace as Record

import pytest

from . import certificate, matching, planner, review
from .panel import A, M, Arm, Origin
from .review_calendar import reference


@pytest.fixture
def example(monkeypatch):
    single = ("ECON 100A",)
    other = ("ECON 140",)
    roster = (("first", single, ("a",)), ("second", other, ("b",)),
              ("third", other, ("c",)), ("not_placed", other, ("c",)))
    catalog = {single[0]: {"lecture_ccn": A, "discussion_ccns": ["a"], "enrolled": 1},
               other[0]: {"lecture_ccn": M, "discussion_ccns": ["b", "c", "d"], "enrolled": 3}}
    parents = {A: A, M: M, "a": A, "b": M, "c": M, "d": M}
    limits = {A: 1, M: 3, "a": 1, "b": 1, "c": 1, "d": 1}
    saved = Origin("mini", "isolate", 0, "edge_guard", "posted__MW1830",
                   (), ("a", "b", "c", ""), 1, None)

    def event(pair, clocks, arm):
        # Wednesday b has a 17:00 conflict only when the second lecture moves earlier.
        # The original second lecture is in the same building and follows after ten minutes.
        times = {A: ("W", arm.a), M: ("W", arm.m), "a": ("R", 660),
                 "b": ("W", 1020), "c": ("F", 660), "d": ("T", 660)}
        return {k: [(day, start+10, start+90, "Test", parents[k], k)]
                for k, (day, start) in times.items()}

    def menu(group):
        course = catalog[group[0]]
        return (course["lecture_ccn"],), (tuple(course["discussion_ccns"]),)

    monkeypatch.setattr(Origin, "roster", property(lambda self: roster))
    monkeypatch.setattr(planner, "calendar", lambda _: {k: Record(capacity=n) for k, n in limits.items()})
    monkeypatch.setattr(planner, "event_table", event)
    monkeypatch.setattr(review.timing, "timetable", lambda *args: {
        k: [r[:5] for r in data] for k, data in event(*args).items()})
    monkeypatch.setattr(review.cc, "checked_caps", lambda _: limits)
    monkeypatch.setattr(review.audit, "section_menu", menu)
    monkeypatch.setattr(review, "sources", lambda: ({k: dict(parent=v) for k, v in parents.items()},))
    for module in (review, planner):
        monkeypatch.setattr(module, "evidence", lambda: ({}, catalog))
    for func in (review.inspect_path, planner.route, review.origin_projection):
        func.cache_clear()
    yield saved, limits
    for func in (review.inspect_path, planner.route, review.origin_projection):
        func.cache_clear()


def test_switch_preserves_person_and_keeps_blank(example):
    base, _ = example
    arm = Arm("MW", 1110, 1020)
    inputs = planner.network(base, arm)
    flow = matching.solve(*inputs)
    options, costs, blocked = review.options(base, arm)
    assert blocked == {"attendance": 1}
    data, rooms = review.origin_projection(base)[:2]
    graph = ([len(row[1]) for row in data], rooms, costs, [row[2] for row in data])
    decoded, proof = certificate.check(*graph, flow)
    assert proof["deficit"] == 0
    final = review.rebuild(base, decoded, options)
    assert final == ["a", "d", "c", ""]
    score, paired, groups = review.audit_assignment(base, arm, final, flow["cost"])
    assert score["conditional_K"] == 3 and score["changed_discussions"] == 1
    assert paired["latest_finish"]["worse"] == 1 and sum(g["N"] for g in groups) == 4
    with pytest.raises(ValueError, match="Lost or replaced"):
        review.audit_assignment(base, arm, ["a", "d", "", "c"], flow["cost"])
    with pytest.raises(ValueError, match="Nontransferable"):
        review.audit_assignment(base, arm, ["a", "d", "d", ""], flow["cost"])


def test_isolated_seat_is_not_a_free_resource(example):
    base, caps = example
    caps["d"] = 0
    arm = Arm("MW", 1110, 1020)
    graph = planner.network(base, arm)
    outcome = matching.solve(*graph)
    rows, proof = certificate.check(*graph, outcome)
    assert proof["deficit"] == 1
    with pytest.raises(ValueError, match="partial flow"):
        review.rebuild(base, rows, review.options(base, arm)[0])


def test_unchanged_roster_never_adds_service(example):
    origin, _ = example
    graph = planner.network(origin, reference(origin))
    outcome = matching.solve(*graph)
    assert outcome["cardinality"] == 3 and outcome["cost"] == 0 and not outcome["changes"]
    bad = replace(origin, assignments=("a", "b", "c"))
    with pytest.raises(ValueError):
        planner.network(bad, reference(origin))
