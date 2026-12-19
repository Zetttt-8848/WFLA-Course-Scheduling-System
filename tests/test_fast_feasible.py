"""The shortcut can supply a witness. Only the general model can prove an optimum."""
from collections import Counter
from copy import deepcopy
from time import monotonic

import pytest
from ortools.sat.python import cp_model

from wfla import fast_feasible
from wfla.audit import audit
from wfla.intake import CATALOG, school_demo
from wfla.io import timetable_rows
from wfla.schema import empty_dataset, normalize
from wfla.solver import candidates, course_sessions, solve


def _small(n=8):
    """All students have two free slots. Each slot can seat only half at study."""
    data = empty_dataset()
    data["config"].update(days=1, periods_per_day=8, scheduling_mode="flexible", quick_feasible=True)
    data["students"] = [dict(id=f"S{i}") for i in range(n)]
    data["teachers"] = [dict(id="T")]
    data["rooms"] = [dict(id="R", capacity=n),
                     dict(id="Z1", capacity=n // 4, types="自修"),
                     dict(id="Z2", capacity=n // 4, types="自修")]
    data["study_rules"] = [dict(grade=11, periods=1, rooms="Z1;Z2", unassigned=1)]
    for i, cid in enumerate(("CHA", "ENB", "MAT", "PHY", "ECO", "HIS")):
        name, group, language, _ = CATALOG[cid]
        data["courses"].append(dict(id=cid, family=cid, name=name, group=group, language=language,
                                    level="HL" if i < 3 else "SL", capacity=n, periods=1))
        data["qualifications"].append(dict(course=cid, teacher="T"))
        data["sections"].append(dict(id=cid + "-A", course=cid))
        for student in data["students"]:
            data["choices"].append(dict(student=student["id"], course=cid))
            data["enrollments"].append(dict(student=student["id"], section=cid + "-A"))
    return normalize(data)


def test_preassigned_264_real_synthetic_fixture():
    data = school_demo(22)
    snapshot = deepcopy(data)
    result = solve(data, 60)
    assert data == snapshot
    assert result["status"] == "FEASIBLE"
    assert result["method"] == "preassigned"
    assert result["audit"] == audit(data, result) == []
    assert len(result["sections"]) == 84
    assert len(result["lessons"]) == 390
    assert len(result["activities"]) == 72
    assert sum(len(item["students"]) for item in result["studies"]) == 1188
    assert result["quality"]["room_cost"] == 144
    assert not result["quality"]["optimal"]
    if result["spread_probe"]:
        # Every lab double contributes one excess period for these 36 sections.
        assert result["quality"]["daily_excess"] == 36
    actual = {(sid, section["id"]) for section in result["sections"] for sid in section["students"]}
    assert actual == {(r["student"], r["section"]) for r in data["enrollments"]}
    assert sum(r["课型"] == "待安排" for r in timetable_rows(data, result)) == 132
    from wfla.rehearsal import rehearse
    tables, report = rehearse(data, result)
    assert report["source"] == "synthetic"
    assert len(tables["pairs"]) <= 30
    assert len(tables["pairs"]) == len(report["accepted"]) + len(report["rejected"])
    assert all(not row["audit"] for row in report["accepted"])
    assert all(r["有效OD"] + r["待安排"] == 264 for r in tables["checks"])
    assert all(r["原地"] + r["同侧"] + r["路线未知"] + r["穿越"] == r["有效OD"] for r in tables["line"])
    with pytest.raises(ValueError):
        rehearse(dict(data, students=[]), result)
    from wfla.showcase import build
    example = build(result)
    assert "ANON-12-0132" in example and "ANON-11-0001" in example
    assert "http://" not in example and "https://" not in example
    with pytest.raises(ValueError):
        build(dict(result, status="UNKNOWN"))
    courses = {c["id"]: c for c in data["courses"]}
    timetable = {lesson["id"]: lesson for lesson in result["lessons"]}
    for section in result["sections"]:
        for idx, session in enumerate(course_sessions(courses[section["course"]]), 1):
            lesson = timetable[f"{section['id']}::{idx}"]
            assert (lesson["kind"], lesson["duration"]) == session


def test_aggregate_study_can_split_rooms_and_individual_free_periods():
    data = _small()
    result = solve(data, 5)
    assert result["method"] == "preassigned" and not audit(data, result)
    assert len(result["studies"]) == 4
    assert all(len(row["students"]) == 2 for row in result["studies"])
    assert Counter(sid for item in result["studies"] for sid in item["students"]) == Counter(
        s["id"] for s in data["students"])


def test_daily_preference_is_removed_if_it_would_block_feasibility():
    data = _small()
    data["config"].update(days=2, periods_per_day=10)
    data["calendar"].append(dict(day=2, grade=11, periods=1))
    for course in data["courses"][:3]:
        course["periods"] = 2
    # Three two-meeting courses cannot each use the only slot on day two.
    result = solve(data, 5)
    assert result["method"] == "preassigned" and not result["spread_probe"]
    assert result["quality"]["daily_excess"] >= 2
    assert not audit(data, result)


@pytest.mark.parametrize("reason", ["bans", "fixed_room", "staff_load", "audit"])
def test_non_applicable_or_failed_shortcut_uses_general_model(reason, monkeypatch):
    data = _small()
    if reason == "bans":
        data["unavailable"].append(dict(kind="teacher", resource="T", day=1, period=1, reason="test"))
    if reason == "fixed_room":
        data["sections"][0]["room"] = "R"
    if reason == "staff_load":
        # A balanced greedy choice overloads T. Only U can take the first three
        # if T is to have room for all three remaining courses.
        data["teachers"][0]["max_periods"] = 3
        data["teachers"].append(dict(id="U", max_periods=3))
        data["qualifications"].extend(dict(teacher="U", course=c["id"]) for c in data["courses"][:3])
    if reason == "audit":
        monkeypatch.setattr(fast_feasible, "audit", lambda *_: ["simulated failure"])
    result = solve(data, 5)
    assert result["status"] in ("FEASIBLE", "OPTIMAL")
    assert result.get("method") != "preassigned"
    assert not audit(data, result)


def test_expired_deadline_does_not_start_search():
    data = _small()
    sections, limits = candidates(data)
    assert fast_feasible.try_preassigned(data, sections, limits, monotonic() - 1) is None


@pytest.mark.parametrize("timeout", [False, True])
def test_large_general_model_accepts_hints_and_keeps_audited_result(timeout, monkeypatch):
    data = _small(100)
    data["config"].update(quick_feasible=False, periods_per_day=10)
    data["courses"][0].update(periods=3, theory_doubles=1)
    data["sections"].reverse()
    data["enrollments"].reverse()
    original = cp_model.CpSolver.solve
    calls = []

    def check(self, model):
        assert not model.validate()
        if calls:
            hint = model.proto.solution_hint
            assert len(hint.vars) > 100 and len(set(hint.vars)) == len(hint.vars)
            if timeout:
                self.parameters.max_time_in_seconds = 0
            else:
                self.parameters.fix_variables_to_their_hinted_value = True
        status = original(self, model)
        calls.append(status)
        return status

    monkeypatch.setattr(cp_model.CpSolver, "solve", check)
    result = solve(data, 10)
    assert len(calls) == 2
    if timeout:
        assert result["status"] == "FEASIBLE" and result["general_status"] == "UNKNOWN"
    else:
        assert calls[-1] in (cp_model.OPTIMAL, cp_model.FEASIBLE)
    assert not audit(data, result)
