"""Offline checks. No external downloads or third-party fixture redistribution."""

import csv
import hashlib
import json

import pytest

from benchmarks.udine import sources, stability
from benchmarks.udine.checker import Lecture, berlin_plan, evaluate, parse
from benchmarks.udine.experiment import (
    KINDS,
    METHODS,
    SUCCESS,
    check_method,
    problem,
    protocol_hash,
    replay_changes,
    run_method,
    samples,
    single_options,
)
from benchmarks.udine.replay import expand
from benchmarks.udine.summarize import aggregate, export, markdown

TEXT = """Name: Example
Courses: 3
Rooms: 2
Days: 2
Periods_per_day: 4
Curricula: 1
Constraints: 1

COURSES:
A P 2 2 20
B P 1 1 12
C T 1 1 10

ROOMS:
rA 20
rB 24

CURRICULA:
G 2 A B

UNAVAILABILITY_CONSTRAINTS:
A 0 2
END.
"""

ROWS = berlin_plan("B B 0 1\nA B 0 3\nA A 0 0\nC A 1 0")


def test_projection_and_normalization():
    extended = TEXT.replace(
        "Constraints: 1",
        "Min_Max_Daily_Lectures: 1 3\nUnavailabilityConstraints: 1\nRoomConstraints: 1",
    )
    for line in ("A P 2 2 20", "B P 1 1 12", "C T 1 1 10", "rA 20", "rB 24"):
        extended = extended.replace(line, line + " 0")
    extended = extended.replace("END.", "ROOM_CONSTRAINTS:\nA rB\nEND.")
    assert parse(TEXT) == parse(extended, extended=True)
    assert ROWS[0] == Lecture(0, 0, "A", "rA")
    assert ROWS[-1] == Lecture(1, 0, "C", "rA")


@pytest.mark.parametrize(
    "bad",
    [
        TEXT.replace("G 2 A B", "G 2 A A"),
        TEXT.replace("G 2 A B", "G 2 A F"),
        TEXT.replace("A 0 2", "A 0 4"),
        TEXT.replace("rB 24", "rA 24"),
        TEXT.replace("Constraints: 1", "Constraints: 2").replace("A 0 2", "A 0 2\nA 0 2"),
        TEXT.replace("END.", ""),
        TEXT + "trailing\n",
    ],
)
def test_reject_bad_data(bad):
    with pytest.raises(ValueError):
        parse(bad)


def test_soft_capacity_distinct_from_repair_requirement():
    inst = parse(TEXT.replace("rA 20", "rA 18"))
    base = evaluate(inst, ROWS)
    assert base == {
        "issues": [],
        "capacity_shortfall_events": 1,
        "score": 10,
        "terms": {"capacity": 2, "days": 5, "compactness": 2, "stability": 1},
    }
    with pytest.raises(ValueError, match="Capacity"):
        problem(inst, ROWS, 0, "teacher")


def test_conflicting_pairs_bans_and_counts():
    inst = parse(TEXT)
    rows = [ROWS[0], Lecture(0, 0, "B", "rA"), Lecture(0, 2, "A", "rB")]
    # Common teacher AND group are one conflicting pair.
    issues = evaluate(inst, rows)["issues"]
    assert sorted(issues) == sorted(
        ["Conflict A B 0 0", "Room occupancy rA 0 0", "Availability A 0 2", "Lecture count C"]
    )
    for row in [Lecture(2, 0, "C", "rB"), Lecture(0, 1, "Z", "rB")]:
        with pytest.raises(ValueError):
            evaluate(inst, [row])


def test_direct_vs_full_and_replay():
    inst = parse(TEXT)
    base = evaluate(inst, ROWS)
    assert single_options(inst, ROWS, 0, "room") == {(0, "rB")}
    assert not single_options(inst, ROWS, 0, "teacher")
    case = problem(inst, ROWS, 0, "teacher")
    assert case["events"][-1]["locked"]
    assert case["events"][0]["starts"] == [0, 1, 3]
    assert case["events"][1]["starts"] == [0, 1, 2, 3]
    direct = run_method(inst, ROWS, 0, "teacher", base, set(), True)
    assert direct == {"status": "INFEASIBLE", "metrics": None, "delta": None}
    full = run_method(inst, ROWS, 0, "teacher", base, set(), False)
    assert full["status"] == "OPTIMAL"
    assert full["metrics"] == dict(changed=2, retimed=2, student_periods=32, distance=2)
    report = expand(case, 0, full)
    assert check_method(inst, ROWS, 0, "teacher", base, set(), False, case, report) == full
    with pytest.raises(ValueError, match="Scope"):
        replay_changes(inst, ROWS, 0, "teacher", report["changes"], True)
    report["changes"][0]["old_start"] = 3
    with pytest.raises(ValueError, match="Wrong origin"):
        replay_changes(inst, ROWS, 0, "teacher", report["changes"], False)
    full["moves"][0]["room_index"] = -1
    with pytest.raises(ValueError, match="room index"):
        expand(case, 0, full)


def test_unknown_and_enumeration_are_separate():
    inst = parse(TEXT)
    base = evaluate(inst, ROWS)
    case = problem(inst, ROWS, 0, "room")
    options = single_options(inst, ROWS, 0, "room")
    assert options
    candidate = run_method(inst, ROWS, 0, "room", base, options, True)
    assert candidate["metrics"]["distance"] == 0
    with pytest.raises(ValueError, match="enumeration"):
        check_method(inst, ROWS, 0, "room", base, options, False, case, {"status": "INFEASIBLE"})
    unknown = check_method(inst, ROWS, 0, "room", base, options, False, case, {"status": "UNKNOWN"})
    assert unknown["metrics"] is unknown["delta"] is None
    stats = aggregate([dict(direct=candidate, full=unknown, direct_options=len(options))])
    assert stats["full"]["UNKNOWN"] == stats["direct_only"] == 1
    assert stats["full"]["INFEASIBLE"] == 0
    assert not stats["metrics"]


def test_refuse_bad_digest_and_no_implicit_download(tmp_path, monkeypatch):
    def no_network(*args, **kwargs):
        pytest.fail("Unexpected request")

    monkeypatch.setattr(sources, "urlopen", no_network)
    with pytest.raises(FileNotFoundError):
        sources.load(tmp_path, "comp01")
    path = tmp_path / "comp01.ctt"
    path.write_bytes(b"changed")
    with pytest.raises(ValueError, match="digest"):
        sources._download(tmp_path, "comp01", "ctt")
    assert path.read_bytes() == b"changed"


def test_frozen_all_pairs_and_scoring(tmp_path):
    base = sources.BASE
    study = json.loads((base / "results.json").read_text(encoding="utf-8"))
    assert study["protocol_sha256"] == protocol_hash()
    inputs = study["inputs"]
    assert list(inputs) == list(sources.PINS)
    expected = []
    for key, original in inputs.items():
        assert not original["issues"]
        assert original["score"] == sources.PINS[key]["score"] == sum(original["terms"].values())
        if key == "comp01":
            assert original["capacity_shortfall_events"] == 4
            assert not original["eligible"]
            continue
        assert original["eligible"] and not original["capacity_shortfall_events"]
        for i, idx in enumerate(samples(original["lectures"]), 1):
            for kind in KINDS:
                expected.append((f"{key}-{i:02}-{kind}", key, kind, idx))
    rows = study["records"]
    assert len(rows) == 144
    assert [(r["case"], r["instance"], r["outage"], r["index"]) for r in rows] == expected
    for r in rows:
        for name in METHODS:
            outcome = r[name]
            if outcome["status"] not in SUCCESS:
                assert outcome["status"] in {"INFEASIBLE", "UNKNOWN"}
                assert outcome["delta"] is outcome["metrics"] is None
                if outcome["status"] == "INFEASIBLE":
                    assert r["direct_options"] == 0
                continue
            moves = outcome["moves"]
            metrics = outcome["metrics"]
            assert metrics["changed"] == len(moves) == len({m["index"] for m in moves})
            assert r["index"] in {m["index"] for m in moves}
            assert metrics["retimed"] == sum(m["shift"] != 0 for m in moves)
            assert metrics["distance"] == sum(abs(m["shift"]) for m in moves)
            assert outcome["delta"] == sum(outcome["term_deltas"].values())
            assert outcome["delta"] == outcome["score"] - inputs[r["instance"]]["score"]
            assert outcome["term_deltas"]["capacity"] == outcome["term_deltas"]["days"] == 0
            if name == "direct":
                assert r["direct_options"] > 0 and len(moves) == 1
                assert metrics["student_periods"] == r["target_size"]
    stats = aggregate(rows)
    assert stats["direct_exact"] == 92 and stats["rescued"] == 46
    assert stats["full"]["INFEASIBLE"] == 6
    assert markdown(study) == (base / "summary.md").read_text(encoding="utf-8")
    assert "| 全部 | 144 | 92 | 92 / 0 / 52 / 0 |" in markdown(study)
    export(study, tmp_path)
    with (tmp_path / "paired.csv").open(encoding="utf-8-sig", newline="") as stream:
        pairs = list(csv.DictReader(stream))
    assert len(pairs) == 144
    assert all(row["direct_changed"] == "" for row in pairs if row["direct_status"] == "INFEASIBLE")


def test_room_refinement_including_original_room():
    # All A lectures begin in rA. The verified seed moves the first one to
    # period 1 in rB. Reusing the free rA makes the room stable again.
    inst = parse(TEXT)
    rows = [ROWS[0], ROWS[1], ROWS[2]._replace(room="rA"), ROWS[3]]
    base = evaluate(inst, rows)
    case = problem(inst, rows, 0, "teacher")
    shifted = {
        "moves": [
            dict(index=0, room_index=1, shift=1, room_changed=True),
            dict(index=1, room_index=1, shift=1, room_changed=False),
        ],
        "status": "FEASIBLE",
        "metrics": dict(retimed=2, changed=2, student_periods=32, distance=2),
    }
    report = expand(case, 0, shifted)
    seed = check_method(inst, rows, 0, "teacher", base, set(), False, case, report)
    record = dict(case="toy", index=0, outage="teacher", direct={"status": "INFEASIBLE"}, full=seed)
    outcome = stability.refine(inst, rows, base, record)
    assert outcome["linked"] and outcome["recovered"] == 1
    assert outcome["swaps"] == [dict(index=0, room_index=0)]
    assert seed["moves"][0]["room_index"] == 1
    # A room-only reassignment remains frozen even if all rooms are available later.
    record["outage"] = "room"
    record["full"] = record["direct"] = run_method(
        inst, rows, 0, "room", base, single_options(inst, rows, 0, "room"), True
    )
    outcome = stability.refine(inst, rows, base, record)
    assert not outcome["linked"] and not outcome["alternatives"] and not outcome["swaps"]


def test_stability_links_to_primary_witnesses():
    base = sources.BASE
    raw = (base / "results.json").read_text(encoding="utf-8")
    primary = {record["case"]: record["full"] for record in json.loads(raw)["records"]}
    follow = json.loads((base / "stability.json").read_text(encoding="utf-8"))
    assert follow["primary_sha256"] == hashlib.sha256(raw.encode()).hexdigest()
    assert len(follow["records"]) == 138 and len(follow["excluded"]) == 6
    for row in follow["records"]:
        seed = primary.pop(row["case"])
        assert seed["delta"] == row["original_delta"]
        assert row["recovered"] == row["original_delta"] - row["final_delta"] >= 0
        moves = {m["index"]: m for m in seed["moves"]}
        for swap in row["swaps"]:
            move = moves[swap["index"]]
            assert move["shift"] and move["room_index"] != swap["room_index"]
    assert follow["excluded"] == [
        dict(case=key, status=seed["status"]) for key, seed in primary.items()
    ]
    assert sum(r["recovered"] for r in follow["records"]) == 9
    assert stability.markdown(follow) == (base / "stability.md").read_text(encoding="utf-8")
