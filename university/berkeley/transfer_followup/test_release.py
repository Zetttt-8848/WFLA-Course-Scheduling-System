"""Check the released aggregates without repeating an optimization."""
from __future__ import annotations

from collections import Counter
from functools import lru_cache

import pytest

from ...campus.runner import read
from ..linked_followup import archive as old
from . import archive, report
from .panel import CFG


@lru_cache(maxsize=1)
def release():
    bundle = read(archive.RELEASE)
    return bundle, list(archive.quick(bundle))


def test_link_every_sibling_and_retain_unknowns():
    bundle, items = release()
    assert bundle["hash"] == "11b766e4bdf73d74c7c95384cce26060005d09ce7e231c10fc1ad41c1a88720e"
    assert len(items) == 1026
    assert len({o.case for o, _, _ in items}) == 6
    assert CFG["gap"] == 15
    history = read(old.RELEASE)["payload"]["rows"]
    indexed = {i for i, row in enumerate(history, 1) if row["identity"]["fixed_conflicts"]
               and row["attempt"]["candidate"] is None}
    linked = []
    for origin, arm, row in items:
        reference = row["identity"]["former_veto"]
        assert row["result"]["K"] is row["result"]["pass_95"] is row["identity"]["permissions"] is None
        if reference:
            linked.append(reference)
            parent = history[reference-1]["identity"]
            assert (origin.case, origin.mode, origin.pair.replace("1830", "1700")) == (
                parent["case"], parent["policy"], parent["pair"])
            assert arm.days == "MW" and arm.m == 1020 and arm.a == 1110
    assert len(linked) == len(indexed) == 24 and indexed == set(linked)


def test_clearance_and_aggregate_gate():
    items = release()[1]
    assert Counter(r["result"]["state"] for _, _, r in items) == {
        "room_overlap": 378, "membership_shortfall": 296, "teaching_conflict": 162,
        "conditional_only": 136, "outside_eligibility_unknown": 54}
    for origin, arm, row in items:
        r = row["result"]
        v = row["attempt"]["veto"]
        if arm.location:
            assert r["conditional_K"] is None and row["attempt"]["flow"] is None
        if r["state"] == "conditional_only":
            assert sum(map(bool, origin.assignments)) == r["conditional_K"]
            assert not v["rooms"] and not v["staff"] and not v["staff_guard"] and not r["deficit"]
            assert r["crossing"] and r["gap"] >= 15
        elif r["state"] == "membership_shortfall":
            assert r["deficit"] > 0 and r["conditional_K"] is None
        if r["crossing"] and arm.a == 1020:
            assert v["staff"] == {"21966/1>21898": 13}


def test_aggregate_inflation_is_rejected():
    origin, arm, row = next((o, a, r) for o, a, r in release()[1] if r["result"]["conditional_K"])
    result = dict(row["result"], conditional_K=len(origin.assignments)+1)
    with pytest.raises(ValueError):
        archive.validate_row(dict(row, result=result), origin, arm)
    bad = dict(row["result"], pass_95=True)
    with pytest.raises(ValueError):
        archive.validate_row(dict(row, result=bad), origin, arm)


def test_ledger_separates_approval_from_retention():
    rows = list(report.progress_rows())
    assert len(rows) == len({(r["scenario_id"],r["run_id"]) for r in rows}) == 1026
    assert all(r["pass_95"] is None and r["K"] is None and r["evidence_type"] == "public_simulation"
               for r in rows)

def test_longer_break_and_strict_same_person_guard():
    rows = release()[1]
    clear = [r for _, _, r in rows if r["result"]["state"] == "conditional_only"]
    assert len({r["identity"]["parent"] for r in clear}) == 38
    assert all(not r["result"]["no_measured_loss"] and r["result"]["staff_long_gap_change"] == 13
               and r["result"]["changed_discussions"] == 0 for r in clear)
    a = [r["result"] for r in clear if r["identity"]["treatment"] == "move_100a"]
    assert len(a) == 76 and all(v["students_later"] == 450 and v["students_more_long_gaps"] == 60 for v in a)
    vetoes = [r["result"] for _, _, r in rows if r["identity"]["treatment"] == "posted_exchange"]
    assert Counter(v["deficit"] for v in vetoes) == {30: 20, 60: 4, 90: 6}
    failed = [r["result"] for _, _, r in rows if r["result"]["state"] == "membership_shortfall"]
    assert sum(s["deficit"] > s["no_option"] for s in failed) == 96
