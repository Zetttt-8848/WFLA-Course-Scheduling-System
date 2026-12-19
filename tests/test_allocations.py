"""Independent checks of allocation objectives, failure modes and replay data."""

import json
import os
import subprocess
import sys
from copy import deepcopy
from itertools import combinations, product
from random import Random

import pytest

from allocations import KINDS, example, solve
from allocations.clubs import scale_example


@pytest.mark.parametrize("kind", KINDS)
def test_public_result_contract_and_no_side_effects(kind):
    data = example(kind)
    original = deepcopy(data)
    result = solve(kind, data)
    assert data == original
    assert result == solve(kind, data)
    assert result["status"] == "OPTIMAL"
    assert all(stage["status"] == "OPTIMAL" for stage in result["details"]["stages"])
    assert result["metrics"] and result["rows"] and result["comparison"]
    assert result == json.loads(json.dumps(result, allow_nan=False))
    for key in ("rows", "comparison"):
        columns = list(result[key][0])
        assert all(
            list(row) == columns and all(isinstance(v, (int, float, str)) for v in row.values())
            for row in result[key]
        )


@pytest.mark.parametrize("kind", KINDS)
def test_invalid_shapes_are_client_errors(kind):
    for bad in (None, False, [], {"unsafe": {}}):
        with pytest.raises(ValueError):
            solve(kind, bad)
    data = example(kind)
    with pytest.raises(ValueError, match="未定义"):
        solve(kind, {**data, "typo": 1})
    with pytest.raises(ValueError, match="字段名") as exc:
        solve(kind, {**data, chr(0xD803): 1})
    assert str(exc.value).encode("utf-8")
    key = next(k for k in data if isinstance(data[k], list))
    data[key][0]["id"] = False
    with pytest.raises(ValueError):
        solve(kind, data)


def test_cli_utf8_duplicate_fields_no_overwrite(tmp_path):
    def run(*args):
        return subprocess.run(
            [sys.executable, "-m", "allocations", "clubs", *args],
            capture_output=True,
            env=dict(os.environ, PYTHONIOENCODING="cp1252"),
        )

    target = tmp_path / "clubs.json"
    assert run("--example", "-o", target).returncode == 0
    assert run("-o", target).returncode != 0
    assert json.loads(target.read_text(encoding="utf-8")) == example("clubs")
    result = run(target)
    assert result.returncode == 0
    assert json.loads(result.stdout)["source"] == "file"
    target.write_text('{"students":[],"students":[]}', encoding="utf-8")
    bad = run(target)
    assert bad.returncode != 0 and "重复" in bad.stderr.decode("utf-8")


def test_clubs_three_student_example_100_reproducible_traces():
    data = example("clubs")
    result = solve("clubs", data)
    first, random, optimized = result["comparison"]
    assert first["覆盖人数"] == 1
    assert optimized["覆盖人数"] == 2 and optimized["第一志愿人数"] == 2
    assert result["metrics"]["零录取率"] == "33.33%"
    assert random["零录取人数"] == 1
    traces = result["details"]["random_trials"]
    assert len(traces) == 100 and result["details"]["random_zero_range"] == [1, 2]
    for idx, trial in enumerate(traces):
        order = ["甲", "乙", "丙"]
        Random(data["seed"] + idx).shuffle(order)
        assert trial["order"] == order
        assert trial["零录取人数"] == (2 if order[0] == "甲" else 1)


def test_clubs_enumerate_acceptable_only_and_unsubmitted_counts():
    data = example("clubs")
    data["students"] += [
        {"id": "丁", "available": ["戏剧"], "choices": None, "limit": 1},
        {"id": "戊", "available": ["戏剧"], "choices": [], "limit": 1},
        {"id": "己", "available": [], "choices": ["戏剧"], "limit": 1},
    ]
    report = solve("clubs", data)
    assert report["metrics"]["未提交"] == 1 and report["metrics"]["无可接受项"] == 1
    assert report["metrics"]["有志愿人数"] == 4 and report["metrics"]["零录取率"] == "50.0%"
    assert report["metrics"]["第一志愿满足率"] == "50.0%"
    assert report["details"]["assignments"]["己"] == []
    data["students"] = data["students"][3:5]
    assert solve("clubs", data)["metrics"]["零录取率"] == "无分母"


def test_clubs_resource_conflicts_interval_boundaries_capacity():
    data = example("clubs")
    a, b = data["sessions"]
    b["when"][1] = "15:44"
    with pytest.raises(ValueError, match="教室"):
        solve("clubs", data)
    b["room"] = "R2"
    b["equipment"] = a["equipment"]
    with pytest.raises(ValueError, match="设备"):
        solve("clubs", data)
    b["equipment"] = []
    data["students"] = data["students"][:1]
    assert solve("clubs", data)["metrics"]["空位"] == 1
    b["when"][1] = "15:45"
    assert solve("clubs", data)["metrics"]["空位"] == 0
    a["reserved"] = 3
    with pytest.raises(ValueError, match="reserved"):
        solve("clubs", data)


def test_clubs_manual_overrides_and_real_promotion():
    data = example("clubs")
    data["withdrawals"] = [{"student": "丙", "session": "戏剧", "reason": "模拟退出"}]
    result = solve("clubs", data)["details"]
    assert result["waitlists"]["戏剧"] == ["甲"]
    assert result["withdrawals"][0]["promoted"] == "甲"
    assert result["after_withdrawals"] == {"甲": ["戏剧"], "乙": ["天文"], "丙": []}
    data["locks"] = [{"student": "甲", "session": "戏剧", "reason": "模拟复核"}]
    assert solve("clubs", data)["details"]["assignments"]["甲"] == ["戏剧"]
    data["current"] = {"丙": ["戏剧"]}
    with pytest.raises(ValueError, match="锁定"):
        solve("clubs", data)


def test_clubs_exact_primary_and_secondary_vs_small_exhaustion():
    data = example("clubs")
    # Each session has one open seat. Exhaust all assignments, including blanks.
    for pair in [["戏剧", "天文"], ["天文"], ["戏剧"], []]:
        data["students"][0]["choices"] = pair
        choices = {s["id"]: s["choices"] for s in data["students"]}
        scores = []
        for a, b in product(["", *choices], repeat=2):
            assignments = [("天文", a), ("戏剧", b)]
            if all(not p or k in choices[p] for k, p in assignments):
                scores.append(
                    (
                        len({a, b} - {""}),
                        sum(bool(p) and k == choices[p][0] for k, p in assignments),
                    )
                )
        best = solve("clubs", data)["comparison"][-1]
        assert (best["覆盖人数"], best["第一志愿人数"]) == max(scores)


def test_scale_example_has_synthetic_ids_and_consistent_resources():
    data = scale_example()
    assert len(data["students"]) == 400 and len(data["sessions"]) == 54
    assert len({(s["room"], tuple(s["when"])) for s in data["sessions"]}) == 54
    assert sum(s["seats"] - s["reserved"] for s in data["sessions"]) == 756


def test_exams_approved_extension_and_shared_students():
    data = example("exams")
    report = solve("exams", data)
    assert report["comparison"][0]["连续考试人次"] == 3
    assert report["comparison"][-1]["连续考试人次"] == 0
    assert report["metrics"]["最多单日场次"] == 1
    assert [e["common"] for e in report["details"]["conflicts"]] == [2, 1]
    assert report["details"]["assignments"]["数学"] == data["exams"][0]["current"]
    assert report["rows"][0]["考场占用"].endswith("10:15")


@pytest.mark.parametrize(
    "cause", ["capacity", "qualification", "equipment", "availability", "candidate"]
)
def test_exams_unsatisfiable_preserves_fixed_times(cause):
    data = example("exams")
    if cause == "capacity":
        data["rooms"][0]["seats"] = 2
    elif cause == "qualification":
        data["invigilators"][0]["qualified"] = ["物理"]
    elif cause == "equipment":
        data["rooms"][0]["features"] = []
    elif cause == "availability":
        data["rooms"][0]["windows"][0][2] = "10:14"
    else:
        data["unavailable"] = {"S1": [["2026-10-12", "10:14", "10:20"]]}
    result = solve("exams", data)
    assert result["status"] == "INFEASIBLE" and not result["rows"]
    assert result["details"]["excluded"] and result["warnings"]


def test_exams_shared_resource_without_shared_candidates():
    data = example("exams")
    _, p, g = data["exams"]
    p["fixed"] = g["fixed"] = True
    # Same start, distinct subjects and applicants. In separate rooms allowed.
    assert solve("exams", data)["status"] == "OPTIMAL"
    g["current"]["room"] = "R1"
    result = solve("exams", data)
    assert result["status"] == "INFEASIBLE"
    assert any("重复使用" in msg for msg in result["warnings"])
    g["current"].update(room="R2", staff="T1")
    data["invigilators"][0]["qualified"].append("地理")
    assert solve("exams", data)["status"] == "INFEASIBLE"


def test_exams_actual_overlap_and_adjacent_only_for_large_gap():
    data = example("exams")
    _, p, g = data["exams"]
    # Same candidate, different rooms and staff. Starts 15 minutes apart.
    p["fixed"] = g["fixed"] = True
    g["students"] = ["S1"]
    g["current"]["start"][1] = "10:30"
    g["starts"] = [g["current"]["start"]]
    r = solve("exams", data)
    assert r["status"] == "INFEASIBLE" and any("共同考生" in msg for msg in r["warnings"])
    g["current"]["start"][1] = "11:15"
    data["rooms"][1]["windows"][0][2] = "13:00"
    data["invigilators"][1]["windows"][0][2] = "13:00"
    data["gap_minutes"] = 180
    r = solve("exams", data)
    assert r["status"] == "OPTIMAL"
    # S1 has 2 back-to-back pairs, S2 has 1. The outer S1 pair is not adjacent.
    assert r["metrics"]["连续考试人次"] == 3
    assert r["details"]["stages"][0]["value"] == -3


def test_volunteer_shortage_training_rest_and_standby():
    data = example("volunteers")
    r = solve("volunteers", data)
    assert r["comparison"][0]["空岗人分钟"] == 75
    assert r["metrics"]["空岗人分钟"] == 30 and r["metrics"]["最长个人分钟"] == 60
    assert r["details"]["assignments"]["D"] == []
    assert r["details"]["assignments"]["B"] == ["V1"]
    assert r["details"]["standby"] == {"C": "V3"}
    assert r["metrics"]["实际临时换班"] == "未提供"
    del data["manual"]
    data["people"] = []
    assert solve("volunteers", data)["metrics"]["空岗数"] == 6


def test_volunteer_no_implicit_consent_and_exact_rest_boundary():
    data = example("volunteers")
    del data["manual"]
    data["shifts"] = data["shifts"][1:3]
    data["people"] = data["people"][:1]
    p = data["people"][0]
    p.update(agreed=["B", "C"], cap=75, rest=11)
    r = solve("volunteers", data)
    assert r["metrics"]["空岗人分钟"] == 60
    p["rest"] = 10
    assert solve("volunteers", data)["metrics"]["空岗人分钟"] == 30
    p["agreed"] = ["B"]
    assert solve("volunteers", data)["metrics"]["空岗人分钟"] == 60
    p["skills"] = []
    assert solve("volunteers", data)["metrics"]["空岗人分钟"] == 105


def test_volunteer_invalid_manual_and_prohibited_roles():
    data = example("volunteers")
    data["manual"]["A"] = ["V4"]
    with pytest.raises(ValueError, match="手排"):
        solve("volunteers", data)
    data["shifts"][0]["role"] = "配送"
    with pytest.raises(ValueError, match="岗位"):
        solve("volunteers", data)


def test_courts_whole_field_overlap_and_waitlist():
    data = example("courts")
    data["cancellations"] = [{"request": "E", "hours_before": 3}]
    r = solve("courts", data)
    assert r["comparison"][0]["覆盖组数"] == 2 and r["comparison"][-1]["覆盖组数"] == 4
    assert r["metrics"]["可用片次"] == 7 and r["metrics"]["已订片次"] == 7
    assert r["details"]["waitlists"]["周四"] == ["B"]
    assert r["details"]["cancellations"][0]["late"] is True
    assert r["details"]["cancellations"][0]["promoted"] == ["B"]
    for name in ["fcfs", "rotation", "assignments", "after_cancellations"]:
        plan = r["details"][name]
        for x, y in combinations(plan.values(), 2):
            assert x["slot"] != y["slot"] or set(x["courts"]).isdisjoint(y["courts"])
        for assignment in plan.values():
            assert assignment["slot"] != "周二"
            if assignment["slot"] == "周四":
                assert set(assignment["courts"]) == {"1", "2", "3"}


def test_courts_capacity_supervision_and_closed_weather():
    data = example("courts")
    for s in data["slots"]:
        s["supervised"] = False
    r = solve("courts", data)
    assert r["metrics"]["可用片次"] == 0 and r["metrics"]["被拒组数"] == 4
    assert r["metrics"]["最长待订周数"] == 4
    data["slots"][3]["supervised"] = True
    data["courts"][2]["capacity"] = 3
    assert solve("courts", data)["metrics"]["已订片次"] == 0
    data["courts"][2]["capacity"] = 4
    assert solve("courts", data)["metrics"]["已订片次"] == 3
    data["slots"][3]["rain"] = True
    assert solve("courts", data)["metrics"]["可用片次"] == 0


def test_courts_overlap_and_duplicate_locks_rejected():
    data = example("courts")
    data["slots"][0]["locked"] *= 2
    with pytest.raises(ValueError, match="重复"):
        solve("courts", data)
    data = example("courts")
    data["slots"][1]["when"] = data["slots"][0]["when"]
    with pytest.raises(ValueError, match="重叠"):
        solve("courts", data)


def test_exams_forced_collision_without_school_timetable():
    data = example("exams")
    for e in data["exams"]:
        del e["current"]
        e["fixed"] = False
        e["starts"] = [e["starts"][0]]
    data["exams"][2]["students"] = ["S1"]
    result = solve("exams", data)
    assert result["status"] == "INFEASIBLE"
    assert any("共同考生" in m for m in result["details"]["forced_collisions"])


def test_solver_preserves_prior_candidate_on_later_timeout(monkeypatch):
    from allocations.common import cp

    original = cp.CpSolver.solve
    calls = []

    def timed(solver, model):
        calls.append(solver)
        return original(solver, model) if len(calls) == 1 else cp.UNKNOWN

    monkeypatch.setattr(cp.CpSolver, "solve", timed)
    r = solve("clubs", example("clubs"))
    assert r["status"] == "FEASIBLE" and r["metrics"]["覆盖人数"] == 2 and r["warnings"]
    assert [s["status"] for s in r["details"]["stages"]] == ["OPTIMAL", "UNKNOWN"]
    r = solve("clubs", example("clubs"))
    assert r["status"] == "UNKNOWN" and not r["rows"] and r["warnings"]


def test_volunteer_same_vacancy_minutes_prefer_more_shifts():
    d = example("volunteers")
    del d["manual"]
    d["people"] = d["people"][:1]
    d["people"][0].update(agreed=["A", "B", "C"], preferred=["B"], cap=60, rest=0)
    d["shifts"] = d["shifts"][:3]
    for i, (start, end) in enumerate([("14:00", "14:30"), ("14:00", "15:00"), ("14:30", "15:00")]):
        d["shifts"][i].update(when=["2026-09-11", start, end], need=1)
    r = solve("volunteers", d)
    assert r["metrics"]["空岗数"] == 1
    assert r["details"]["assignments"] == {"A": ["V1"], "B": [], "C": ["V1"]}
