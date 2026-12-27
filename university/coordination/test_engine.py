"""Functional, oracle, tamper and failure-mode tests."""
from copy import deepcopy

import pytest

from ..campus import fixtures as f
from ..campus.disrupt import design
from ..campus.protocol import digest, freeze
from ..campus.schema import Invalid
from .fixtures import recovery_system, tiny, unequal
from .oracle import exhaustive
from .runner import execute, repair, verify
from .engine import solve


def test_reference():
    result = exhaustive()
    assert len(result["groups"]) == 45
    assert sum(x["alternatives"] for x in result["joint"]) == 192


def test_no_dropped_people():
    d = unequal()
    result = execute(d)
    raw, summary = result["solver"], result["summary"]
    assert (raw["groups"], raw["cells"], raw["flow_arcs"]) == (2, 5, 3)
    assert (summary["K"], summary["N"], summary["pass_95"]) == (52, 64, None)
    assert summary["equity"]["worst"] == [0, 1]
    assert [["major", "Blocked"], 4] in summary["equity"]["zero_possible"]
    assert summary["equity"]["largest_capped_shortfall"] == [1, 8]


def test_incomplete_and_double_major():
    d = f.capacity_demo(2, 4)
    d["students"][0]["majors"] = ["A", "B"]
    d["students"][1]["majors"] = ["B", "C"]
    d["students"][2].update(incomplete=True)
    d["students"][3].update(incomplete=True)
    result = execute(d)
    assert result["audit"]["K"] == 2 and result["audit"]["N"] == 4
    assert len(result["solver"]["plan"]["assignments"]) == 4
    assert result["summary"]["groups_below"] > 0


def test_preservation_and_locks():
    d = f.capacity_demo(1, 3)
    old = execute(d)["solver"]["plan"]
    wins = [u for u, allocation in old["assignments"].items() if allocation]
    assert len(wins) == 1
    u = wins[0]
    revised = execute(d, before=old, preserve=wins, locked_people=wins)
    assert revised["solver"]["plan"] == old
    v = next(other for other in old["assignments"] if other != u)
    assert solve(d, before=old, preserve=[v], locked_people=[u])["status"] == "INFEASIBLE"
    with pytest.raises(Invalid):
        execute(d, preserve=["not-an-ID"])


def test_identity_and_capacity_tampering():
    d, _ = tiny()
    result = execute(d)
    m, raw = result["manifest"], result["solver"]
    bad = deepcopy(raw)
    bad["completion_hash"] = digest([])
    with pytest.raises(Invalid):
        verify(d, m, bad)
    bad = deepcopy(raw)
    bad["plan"]["open"]["L"] = "a"
    with pytest.raises(Invalid):
        verify(d, m, bad)
    bad = deepcopy(d)
    bad["students"][0]["year"] = "4"
    with pytest.raises(Invalid):
        execute(bad, manifest=m)


def test_timeout_and_budget():
    d = f.joint_demo()
    for limit in (dict(seconds=0), dict(max_routes=1)):
        raw = solve(d, **limit)
        assert raw["status"] == "UNKNOWN" and raw["plan"] is None
    with pytest.raises(Invalid):
        solve(d, workers=2)
    with pytest.raises(Invalid):
        solve(d, change_ceiling=-1)


def test_zero_demand():
    d = f.capacity_demo(1, 1)
    d["students"][0].update(requests=[], min_credits=0, no_demand_reason="external placement")
    result = execute(d)
    assert result["summary"]["N"] == 0
    assert result["summary"]["threshold_met"] is None


def test_restore_and_entrant():
    d, p = recovery_system()
    before = digest([d, p])
    event = design(d, p, "demand_surge", "light", cutoff="2026-09-14")
    report = repair(d, p, event, strategies=["global"])
    b = report["methods"]["global"]
    assert report["manifest"] == freeze(report["changed"])
    assert b["change"]["new_N"] == 2
    assert b["change"]["new_K"] == 0
    assert b["change"]["newly_unserved"] == 0
    assert not b["change"]["all_service_tests"]
    assert digest([d, p]) == before


def test_local_fixed_and_changed_teachers():
    d, p = recovery_system()
    event = design(d, p, "lab_closure", "light", cutoff="2026-09-14")
    report = repair(d, p, event, strategies=["none", "local", "global"])
    for method in ("local", "global"):
        b = report["methods"][method]
        assert b["audit"]["valid"] and b["change"]["newly_unserved"] == 0
        assert b["change"]["affected"] == b["change"]["recovered"] == 10
        assert b["change"]["changed_sections"] == 1


@pytest.mark.parametrize("factory", [f.cross_listed, f.registration_demo,
    lambda: f.registration_budget(0, redistribute=True), lambda: f.registration_budget(2)])
def test_linked_and_reserved(factory):
    d = factory()
    normal, expanded = execute(d), execute(d, expand=True)
    assert normal["audit"]["valid"]
    assert normal["summary"]["equity"] == expanded["summary"]["equity"]
    assert normal["summary"]["K"] == expanded["summary"]["K"]
