"""One-extra-day witnesses are optional, whole-interval and scope-limited."""
from copy import deepcopy
import json
from pathlib import Path

import pytest

from benchmarks.second_day import _selection
from repair import verify
from wfla.exchange import scan_exchange, suggest_exchange
from wfla.repair_adapter import audit_replay, build_problem
from wfla.repair_demo import fixture


def _event(key, start, starts, room, size, duration=1):
    return dict(id=key, start=start, starts=starts, room=room, rooms=["A", "B"],
                duration=duration, size=size, locked=False, resources=["group:G", "teacher:" + key])


def _problem():
    return dict(days=3, periods=4, breaks=[2], rooms={"A": 10, "B": 10},
                events=[_event("X", 0, [0, 4, 8], "A", 10), _event("Y", 4, [0, 4], "B", 8)],
                blocked=[], outages=[dict(resource="teacher:X", slot=0)])


def test_direct_move_beats_closer_swap_and_all_room_assignments_count():
    problem = _problem()
    original = deepcopy(problem)
    report, counts = scan_exchange(problem)
    assert problem == original
    assert report["status"] == "FEASIBLE"
    assert report["metrics"] == dict(retimed=1, changed=1, student_periods=10, distance=8)
    assert report["changes"][0]["room"] == "A"
    assert counts == {2: {"exchange": 1, "exchange_assignments": 4}, 3: {"move": 1, "move_assignments": 2}}
    assert not verify(problem, report)
    problem["blocked"] = [dict(resource="room:A", slot=8)]
    assert suggest_exchange(problem)["changes"][0]["room"] == "B"


def test_student_periods_precede_distance_then_ties_favor_nearer_day():
    problem = _problem()
    problem["events"].append(_event("Z", 8, [0, 8], "B", 1))
    report = suggest_exchange(problem)
    assert report["metrics"] == dict(retimed=2, changed=2, student_periods=11, distance=16)
    assert [c["id"] for c in report["changes"]] == ["X", "Z"]
    problem["events"][2]["size"] = 8
    assert suggest_exchange(problem)["changes"][1]["id"] == "Y"


def test_double_and_single_can_exchange_only_when_entire_intervals_fit():
    problem = _problem()
    problem["events"][0].update(starts=[0, 4], duration=2)
    problem["outages"][0]["slot"] = 1
    problem["rooms"].update(B=8, C=10)
    problem["events"][0]["rooms"].append("C")
    problem["blocked"].append(dict(resource="room:A", slot=5))
    report, counts = scan_exchange(problem)
    assert report["metrics"] == dict(retimed=2, changed=2, student_periods=28, distance=8)
    assert [c["start"] for c in report["changes"]] == [4, 0]
    assert [c["room"] for c in report["changes"]] == ["C", "B"]
    assert counts[2]["exchange_assignments"] == 2
    assert not verify(problem, report)
    problem["blocked"].append(dict(resource="room:C", slot=5))
    assert suggest_exchange(problem) is None
    problem["blocked"] = [dict(resource="group:G", slot=5)]
    assert suggest_exchange(problem) is None


def test_never_grant_new_starts_or_displace_frozen_events():
    problem = _problem()
    problem["events"][0].update(starts=[0, 2])
    assert suggest_exchange(problem) is None
    problem["events"][0].update(starts=[0, 5, 7], duration=2)
    assert suggest_exchange(problem) is None  # lunch boundary and day boundary
    problem["events"][0].update(starts=[0, 4], duration=1)
    problem["events"][1]["locked"] = True
    assert suggest_exchange(problem) is None
    problem["events"][1].update(locked=False, starts=[4])
    assert suggest_exchange(problem) is None


def test_two_directly_affected_lessons_must_both_relocate():
    problem = _problem()
    problem["outages"].append(dict(resource="teacher:Y", slot=4))
    report = suggest_exchange(problem)
    assert [c["direct"] for c in report["changes"]] == [True, True]
    assert not verify(problem, report)
    problem["events"][1].update(locked=True)
    assert suggest_exchange(problem) is None


def test_published_selection_replays_and_keeps_all_unresolved_cases():
    directory = Path(__file__).resolve().parents[1] / "benchmarks"
    source = json.loads((directory / "school-pairs.json").read_text(encoding="utf-8"))
    recorded = json.loads((directory / "second-day.json").read_text(encoding="utf-8"))
    data, result = fixture()
    expected = _selection(source, data, result)
    assert len(expected) == len(recorded["rows"]) == 129
    assert expected == {row["lesson"] for row in recorded["rows"]}
    assert sum(r["status"] == "NO_MATCH" for r in recorded["rows"]) == 117
    successes = [row for row in recorded["rows"] if row["status"] == "FEASIBLE"]
    later = sum(max(map(int, r["options_by_day"])) > 1 + r["start"] // recorded["periods_per_day"]
                for r in successes)
    assert recorded["summary"]["target_day"] == dict(later_available=later, earlier_only=len(successes) - later)
    with pytest.raises(ValueError):
        _selection(dict(source, baseline_sha256="stale"), data, result)
    for method in ("move", "exchange", None):
        row = next(r for r in recorded["rows"] if r.get("method") == method)
        original = result["lessons"][row["index"]]
        assert original["id"] == row["lesson"]
        group = next(s for s in result["sections"] if s["id"] == original["section"])
        day, period = divmod(row["start"], recorded["periods_per_day"])
        ban = dict(kind="teacher", resource=group["teacher"], day=day+1, period=period+1)
        problem = build_problem(data, result, [ban], scope="week")
        report = suggest_exchange(problem)
        if not method:
            assert report is None
            continue
        assert report["changes"] == row["changes"]
        assert report["metrics"] == row["metrics"]
        assert [result["lessons"][i]["id"] for i in row["indices"]] == [c["id"] for c in row["changes"]]
        assert not audit_replay(data, result, problem, report)
        assert suggest_exchange(build_problem(data, result, [ban])) is None
