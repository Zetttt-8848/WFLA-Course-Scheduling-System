"""Cross-check the generic repair engine against WFLA's independent auditor."""
from copy import deepcopy

import pytest

from wfla.audit import audit
from wfla.repair_adapter import apply_repair, audit_replay, build_problem
from wfla.room_swap import swap_example
from wfla.schema import normalize


def _sample():
    data, result, _ = swap_example()
    data["rooms"].append(dict(id="AUX:1", capacity=20))
    result.update(status="OPTIMAL", method="preassigned", quality={"optimal": True},
                  seconds=3, spread_probe=True, parent_run=2)
    return normalize(data), result


def _outage(kind="room", resource="L1", period=4):
    return dict(kind=kind, resource=resource, day=1, period=period)


def _event(problem, key):
    return next(e for e in problem["events"] if e["id"] == key)


def _lab():
    data, result = _sample()
    data["config"]["periods_per_day"] = 8
    data["courses"][0].update(periods=2, lab_periods=2, lab_doubles=1, lab_type="科学")
    for room in data["rooms"][:2]:
        room["types"] = "普通;科学"
    data["rooms"].extend([dict(id="LAB", capacity=20, types="科学"),
                          dict(id="SMALL", capacity=19, types="科学")])
    for lesson in result["lessons"]:
        if lesson["start"] == 0:
            lesson.update(kind="lab", duration=2)
        else:
            lesson["start"] += 1
    return normalize(data), result


def _commitments():
    data, result = _sample()
    data["config"]["periods_per_day"] = 8
    ids = [s["id"] for s in data["students"]]
    data["rooms"].extend([dict(id="HALL", capacity=40),
                          dict(id="STUDY", capacity=40, types="自修")])
    data["teachers"].append(dict(id="FIXED-T"))
    data["events"].append(dict(id="EVENT", name="固定", day=1, period=4, duration=2, teacher="FIXED-T"))
    data["activities"].append(dict(id="TOK", teacher="T1-A", admin_classes="L1;R1"))
    result["activities"] = [dict(id="COMMON:TOK::1", activity="TOK", start=6, duration=1, room="HALL")]
    data["study_rules"].append(dict(grade=11, rooms="STUDY", periods=1))
    result["studies"] = [dict(id="STUDY:1", students=ids, start=7, duration=1, room="STUDY")]
    return normalize(data), result


def test_build_preserves_existing_constraints_freezes_and_actual_resources():
    data, result = _sample()
    data["sections"].append(dict(id="C4-A", course="C4", room="L1"))
    data["teachers"].append(dict(id="UNUSED"))
    data["unavailable"].extend([_outage("room", "AUX:1", 1), _outage("teacher", "UNUSED")])
    result["locks"] = [dict(id="P2-B", teacher="T2-B", start=1, room="R1")]
    data = normalize(data)
    original = deepcopy((data, result))
    p = build_problem(data, result, [_outage(), _outage()], frozen=["P1-A"])
    assert p["outages"] == [{"resource": "room:L1", "slot": 3}]
    assert p["blocked"] == [{"resource": "room:AUX:1", "slot": 0}]
    assert _event(p, "P1-A")["locked"] and _event(p, "P2-B")["locked"]
    fixed = _event(p, "P4-A")
    assert fixed["rooms"] == ["L1"] and len(fixed["starts"]) == 6
    assert {"teacher:T3-A", "student:A01", "section:C4-A"} <= set(fixed["resources"])
    assert _event(p, "P4-B")["rooms"] == ["L1", "R1", "AUX:1"]
    assert p["events"] == build_problem(data, result, [], frozen=["P1-A"])["events"]
    assert (data, result) == original


def test_strict_blocks_and_flexible_calendar_are_preserved():
    data, result = _sample()
    data["config"].update(days=2, scheduling_mode="strict")
    for s in result["sections"]:
        s["block"] = int(s["course"][1:])
    result["block_slots"] = [dict(grade=11, slot=p, block=p % 6 + 1) for p in range(12)]
    assert _event(build_problem(data, result, [], scope="week"), "P4-A")["starts"] == [3, 9]
    assert _event(build_problem(data, result, [], scope="day"), "P4-A")["starts"] == [3]

    data, result = _lab()
    data["config"]["days"] = 2
    data["calendar"].append(dict(day=2, periods=2, grade=11))
    week = _event(build_problem(data, result, [], scope="week"), "P1-A")
    assert week["starts"] == [0, 1, 2, 4, 5, 6, 8]
    assert week["rooms"] == ["L1", "R1", "LAB"]
    assert _event(build_problem(data, result, [], scope="room"), "P1-A")["starts"] == [0]


def test_mini_classes_keep_a_single_physical_room():
    data, result = _sample()
    ids = {"A01", "B01", "B02"}
    data["students"] = [s for s in data["students"] if s["id"] in ids]
    data["choices"] = [ch for ch in data["choices"] if ch["student"] in ids]
    for s in result["sections"]:
        s["students"] = sorted(ids.intersection(s["students"]))
    p = build_problem(data, result, [_outage()])
    assert all(e["rooms"] == [e["room"]] for e in p["events"])


@pytest.mark.parametrize("outage", [
    _outage("student", "A01"), _outage("teacher", "NOT-A-TEACHER"), _outage("room", "MISSING"),
    _outage(period=9), _outage(period=0), _outage(period=True), {**_outage(), "day": 0},
])
def test_rejects_invalid_bans(outage):
    with pytest.raises(ValueError):
        build_problem(*_sample(), [outage])


def test_baseline_audit_and_no_unrecognized_scope_or_frozen_lesson():
    data, result = _sample()
    with pytest.raises(ValueError):
        build_problem(data, result, [], scope="term")
    with pytest.raises(ValueError):
        build_problem(data, result, [], frozen=["missing"])
    with pytest.raises(ValueError):
        build_problem(data, {**result, "status": "UNKNOWN"}, [])
    result["locks"] = [dict(id="P2-B", teacher="T2-B", start=4, room="R1")]
    with pytest.raises(ValueError, match="独立审计"):
        build_problem(data, result, [])
    result["locks"] = []
    result["lessons"][0]["duration"] = 2
    with pytest.raises(ValueError, match="独立审计"):
        build_problem(data, result, [])


def test_double_repair_on_second_period_preserves_both_slots_and_parent():
    from repair import solve

    data, result = _lab()
    result["locks"] = [dict(id="P1-B", teacher="T1-B", start=0, room="R1")]
    original = deepcopy((data, result))
    outages = [_outage(period=2)] * 2
    p = build_problem(data, result, outages, scope="room")
    report = solve(p)
    assert report["status"] == "OPTIMAL" and report["metrics"]["changed"] == 1
    assert report["metrics"]["retimed"] == 0
    assert audit_replay(data, result, p, report) == []
    revised, candidate = apply_repair(data, result, outages, report, scope="room")
    assert (data, result) == original
    assert len(revised["unavailable"]) == 1
    assert candidate["status"] == "FEASIBLE" and candidate["repair"]["status"] == "OPTIMAL"
    assert not {"seconds", "quality", "spread_probe", "parent_run"}.intersection(candidate)
    assert candidate["locks"] == result["locks"]
    assert candidate["sections"] == result["sections"]
    assert candidate["lessons"][0] == dict(result["lessons"][0], room="LAB")
    assert candidate["lessons"][1:] == result["lessons"][1:]
    assert audit(revised, candidate, candidate["locks"]) == []
    assert audit(revised, result)
    candidate["sections"][0]["students"].clear()
    assert (data, result) == original


def test_teacher_absence_requires_two_retimings_or_explicit_failure():
    from repair import solve

    data, result = _sample()
    outages = [_outage("teacher", "T3-A")]
    problem = build_problem(data, result, outages)
    assert solve(problem, direct=True)["status"] == "INFEASIBLE"
    assert solve(build_problem(data, result, outages, frozen=["P4-A"]))["status"] == "INFEASIBLE"
    report = solve(problem)
    assert report["status"] == "OPTIMAL" and report["metrics"]["retimed"] == 2
    assert report["metrics"]["changed"] == 2
    revised, candidate = apply_repair(data, result, outages, report)
    assert not audit(revised, candidate) and candidate["sections"] == result["sections"]
    assert audit_replay(data, result, problem, report, direct=True)


def test_common_study_and_roomless_commitments_are_locked():
    from repair import solve

    data, result = _commitments()
    base = build_problem(data, result, [_outage()])
    for key in ("COMMON:TOK::1", "STUDY:1", "FIXED:EVENT:1", "FIXED:EVENT:2"):
        assert _event(base, key)["locked"]
    assert _event(base, "FIXED:EVENT:2")["rooms"] == []
    revised, candidate = apply_repair(data, result, [_outage()], solve(base))
    assert revised["events"] == data["events"]
    assert candidate["studies"] == result["studies"] and candidate["activities"] == result["activities"]
    for outage in (_outage("teacher", "FIXED-T", 5), _outage("room", "HALL", 7),
                   _outage("room", "STUDY", 8)):
        report = solve(build_problem(data, result, [outage]))
        assert report["status"] == "INFEASIBLE"
        with pytest.raises(ValueError):
            apply_repair(data, result, [outage], report)


def test_tampered_or_stale_repair_rejected():
    from repair import solve

    data, result = _sample()
    problem = build_problem(data, result, [_outage()])
    report = solve(problem)
    with pytest.raises(ValueError):
        apply_repair(data, result, [_outage()], report, frozen=["P4-A"])
    bad = deepcopy(report)
    bad["metrics"]["changed"] += 1
    with pytest.raises(ValueError):
        apply_repair(data, result, [_outage()], bad)
    assert audit_replay(data, result, problem, bad)
    bad = deepcopy(report)
    bad["changes"][0]["room"] = "R1"
    with pytest.raises(ValueError):
        apply_repair(data, result, [_outage()], bad)
