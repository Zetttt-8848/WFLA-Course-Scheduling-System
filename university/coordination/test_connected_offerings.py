"""Pressure reduction, graph integrity and exact global fallback."""
from copy import deepcopy

import pytest

from ..campus.choices import Instance
from ..campus.protocol import freeze
from ..campus.schema import Invalid
from . import connected_offerings as solve, connected_offerings_audit as check


@pytest.fixture(scope="module")
def exercises():
    return check.checks()


def test_all_micro_and_structural_cases(exercises):
    small, pressure = exercises["exhaustive"], exercises["structural"]
    assert len(small) == 18 and len(pressure) == 8
    assert all(r["verified"] == (r["valid"] > 0) for r in small)
    assert all(r["K"] == 16 and r["bound"]["full"] == 16 and r["pass_95"] is None for r in pressure)
    assert {r["name"] for r in pressure} == set(check.STRUCTURES)


def test_proposal_failure_restores_essential_room(exercises):
    case = next(x for x in exercises["structural"] if x["name"] == "restore")
    assert case["graph"]["before"]["count"] == 1
    assert case["graph"]["after"]["count"] == 15
    assert case["proposal"] == "COMPONENT_INFEASIBLE"
    assert case["route"] == "joint" and case["K"] == 16


def test_unchanged_hard_commitments(exercises):
    items = {row["name"]: row["graph"] for row in exercises["structural"]}
    assert items["room"]["after"]["count"] == items["teacher"]["after"]["count"] == 16
    assert items["mandatory"]["deferred"] == items["features"]["deferred"] == items["date"]["deferred"] == 15
    assert items["pool"]["after"]["count"] == items["minimum"]["after"]["count"] == 1
    assert items["minimum"]["deferred"] == 0


def test_one_combined_physical_search_limit():
    doc = check.hub("teacher")
    m = freeze(doc)
    trial = solve.solve(doc, seed=m["seed"], **m["limits"])
    raw = deepcopy(trial)
    events = raw["proposal"]["details"]["stages"]
    second = events[1]
    assert second["name"] == "component"
    second["allocated_s"] = 20.0
    with pytest.raises(Invalid, match="reset"):
        solve.review(doc, m, raw)
    assert solve.review(doc, m, trial)[1]["K"] == 16


def test_offers_and_eligible_positions_are_immutable():
    doc = check.hub("features")
    original = deepcopy(doc)
    inst = Instance(doc)
    offered = set(inst.placements)
    _, _, omitted, info = solve.analyze(inst)
    assert info["threshold"] == 16
    assert ("S0", "other") not in omitted
    assert inst.placements.keys() == offered and doc == original


def test_full_restoration_receipt_required():
    doc = check.hub("restore")
    m = freeze(doc)
    result = solve.solve(doc, seed=m["seed"], **m["limits"])
    result["proposal"]["restoration"]["deferred_restored"] -= 1
    with pytest.raises(Invalid, match="restored|recovered"):
        solve.review(doc, m, result)
