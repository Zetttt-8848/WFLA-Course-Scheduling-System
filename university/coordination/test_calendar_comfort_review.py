"""Independent finite products, replay receipts and protection against selective reporting."""
from copy import deepcopy
from time import monotonic

import pytest

from ..campus import metrics
from ..campus.audit import audit
from ..campus.protocol import digest
from ..campus.schema import Invalid
from . import calendar_comfort as rule, calendar_comfort_audit as independent
from . import calendar_comfort_review as review, calendar_comfort_study as driver
from .new_offerings import without_hints
from .test_calendar_comfort import exchange
from .test_calendar_comfort_options import menu


def source_row(checked):
    return dict(school="test.example", proof={}, failure=None, identity={"limits": {"seconds": 20}},
                result=dict(K=checked["K"], N=checked["N"], hard_violations=0, status="observed_only",
                            candidate_s=1, within_memory=True, threshold_met=checked["K"] == checked["N"]))


@pytest.mark.parametrize("case", ["cross", "harm", "partial", "unknown", "locked", "secondary", "weights"])
def test_whole_panel_review_of_exact_miniatures(monkeypatch, case):
    original = menu() if case == "weights" else exchange(case)
    doc, blind, plan, prior, loads = original
    previous = source_row(prior)
    monkeypatch.setattr(review, "reference", lambda *args: original)
    row = driver.one(previous, {"identity": {"seconds": 20}}, {}, monotonic())
    assert row["failure"] is None and row["result"]["exhaustive"]
    packet = driver.details(row)
    search = packet["search"]
    proof = independent.independent_walk(blind, plan, prior, loads, search, explain=True)
    if case == "harm":
        assert proof["personal"]["student/peak"] == 1
    assert row["result"] == review.rollup(previous, packet, row["peak_mib"], 20, None)
    assert len(packet["schedules"]) == (2 if case == "weights" else 1)
    assert len(row["result"]["candidates"]) == 3
    for name, entry in row["result"]["candidates"].items():
        assert entry["K"] == prior["K"] and entry["pass_95"] is None
        assert entry["primary"] is (case in ("cross", "partial"))
        if case == "partial":
            assert entry["roles"]["student"]["active"] == 1 and not row["result"]["source"]["threshold_met"]
        if case == "weights":
            assert entry["first"] == "peak_p95_all"
    stale = deepcopy(packet)
    del stale["search"]["winners"]["student"]
    with pytest.raises(Invalid):
        review.rollup(previous, stale, 50, 20, None)
    invalid = deepcopy(packet)
    invalid["search"]["admitted_s"]["equal"] = 21
    with pytest.raises(Invalid):
        review.rollup(previous, invalid, 50, 20, None)
    assert review.rollup(previous, packet, 769, 20, None)["candidates"] == {}


@pytest.mark.parametrize("kind", ["term", "dated", "one_missing"])
def test_known_subtotals_cannot_increase_behind_unknown_totals(kind):
    doc, _, old_plan, _, _ = exchange("cross")
    for s in doc["sections"]:
        if s["course"] not in "BF":
            continue
        minutes = 15 if s["course"] == "B" else 40
        if kind == "dated":
            s["dated_work"] = [dict(source="Illustrative grading", date="2026-09-10", grading_minutes=minutes)]
        elif kind != "one_missing" or s["course"] == "B":
            s.update(grading_minutes=minutes, workload_source="Illustrative term")
    blind = without_hints(doc)
    plan = dict(old_plan, input_hash=digest(blind))
    checked = audit(blind, plan)
    loads = metrics.measure(blind, checked, daily=True)
    assert all(person["grading_minutes"] is None for person in loads["instructor"]["people"].values())
    result = rule.solve(blind, plan, checked, loads, seconds=10)
    explain = independent.independent_walk(blind, plan, checked, loads, result, explain=True)
    key = "coverage_" if kind == "one_missing" else "measured_"
    assert explain["personal"]["instructor/" + key + "grading_minutes"] == 1
    assert result["proof"]["categories"]["protected"] == 1
    assert all(row["index"] == 0 for row in result["winners"].values())


@pytest.mark.parametrize("defect", ["missing", "over_time", "over_memory", "invalid"])
def test_missing_or_late_source_has_no_new_credits(monkeypatch, defect):
    source = source_row(exchange("cross")[3])
    source["result"].update(dict(missing={"K": None}, over_time={"candidate_s": 21},
                                 over_memory={"within_memory": False}, invalid={"hard_violations": 1})[defect])
    def forbid(*args, **kwargs):
        pytest.fail("An invalid reference reached the optimizer")
    monkeypatch.setattr(rule, "solve", forbid)
    row = driver.one(source, {"identity": {"seconds": 20}}, {}, monotonic())
    assert row["proof"] is None and row["result"]["candidates"] == {}
    assert row["result"]["source"]["K"] == source["result"]["K"]
    assert row["result"]["status"] == review.eligibility(source)


def test_partial_prefix_stays_unresolved_even_when_one_witness_improves():
    original = menu()
    ticks = iter([0, 1, 2, 3, 4, 5, 20, 21])
    search = rule.solve(*original[1:], seconds=20, clock=lambda: next(ticks))
    payload = review.adjudicate(original, search)
    totals = review.rollup(source_row(original[3]), payload, 100, 20, None)
    assert totals["status"] == "timeout" and not totals["exhaustive"]
    assert totals["checked"] == 2 < totals["domain"]
    assert totals["candidates"]["student"]["edits"] == 1
    search["proof"]["examined"] = 3
    with pytest.raises(Invalid):
        review.verify_receipt(search, 20)


def test_person_date_changes_keep_overlapping_losses_and_unknown_measurements():
    rows = {"A": {"daily": {"01": {"intensity_minutes": 4, "meal_window": 0}, "02": {}}}}
    new = {"A": {"daily": {"01": {"intensity_minutes": 7, "meal_window": 30}, "03": {}}}}
    days = independent.daily(rows, new)
    assert days["common"] == days["added"] == days["dropped"] == days["improved_and_worse"] == 1
    assert days["unchanged"] == days["worse_only"] == days["improved_only"] == 0
    assert days["by_metric"]["prep_window"]["worse"] is None
