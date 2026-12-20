from collections import Counter, defaultdict
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import json

import pytest

from ..campus import runner
from ..campus.choices import Instance
from ..campus.diagnostics import seat_cuts
from ..campus.protocol import freeze, verified_scope
from ..campus.schema import validate
from ..policies.offerings import meetings, rooms
from . import SCENARIOS, build
from .cohort import HERE, SCHOOL, apportion, inputs, read
from .coverage import render
from .registration import checked, generate, registration, replay, run
from .supply import overlaps, rejection


@pytest.fixture(scope="module")
def base():
    return checked("base")


def test_prespecified_units_have_distinct_inputs_and_no_solver_results():
    reg = read("registry.json")
    assert reg == registration()
    rows = reg["units"]
    assert set(rows) == set(SCENARIOS)
    assert len({r["input_hash"] for r in rows.values()}) == len(rows)
    assert len({rows[k]["demand_hash"] for k in ("base", "ceiling", "tight", "travel15")}) == 1
    assert [rows[k]["N"] for k in ("light", "base", "surge")] == [421, 632, 843]
    assert all("K" not in r for r in rows.values())
    with pytest.raises(ValueError):
        build("all-students")


def test_public_crosswalk_is_current():
    assert (HERE / "COVERAGE.md").read_text(encoding="utf8") == render()


def test_margins_residuals_and_skipped_ds(base):
    weights, programs, _, scope, _ = inputs()
    assert sum(weights.values()) == 2528
    assert len(programs) == len(weights) == 17
    assert scope["excluded_x_ds"]["gap"] == 34
    assert scope["excluded_x_ds"]["use"] == "excluded"
    people = base["students"]
    assert len(people) == len({p["id"] for p in people}) == 632
    counts = Counter(p["majors"][0] for p in people)
    assert counts == apportion(weights, 4)
    assert set(counts) == set(weights)
    assert sum(abs(4 * counts[k] - v) >= 4 for k, v in weights.items()) == 0
    assert apportion({"B": 1, "A": 1}, 2) == {"A": 1, "B": 0}
    assert apportion({"A": 1}, 2) == {"A": 1}
    assert scope["school_context_only"]["undergraduate"] == 39393
    assert base["population"]["enrolled_count"] is None
    assert not verified_scope(base, freeze(base))


def test_every_request_is_a_credited_sample_row(base):
    evidence = base["evidence"]
    assert (evidence["sample_credit_hours"], evidence["included_credit_hours"]) == (9975, 5740)
    weights, plans, _, _, _ = inputs()
    credits = {x["id"]: x["credits"] for x in base["courses"]}
    assert len(credits) == 10
    for p in base["students"]:
        major, = p["majors"]
        assert major in weights
        entries = plans[major]["entries"]
        total = 0
        assert len(p["requests"]) >= 2
        for request in p["requests"]:
            codes, hours = entries[int(request["id"].split("-")[1]) - 1]
            assert set(request["courses"]) <= set(codes)
            assert {credits[c] for c in request["courses"]} == {hours}
            assert request["mandatory"] and request["count"] == 1
            total += hours
        assert total == p["min_credits"] == p["max_credits"] < plans[major]["hours"]
    assert sum(len(p["requests"]) for p in base["students"]) == 1874
    rows = {p["program"]: p["rows"] for p in evidence["sample_sequences"]}
    assert rows["B.S. CS + Chemistry"][0]["selected"] == ["CHEM 232", "CHEM 236"]
    assert rows["B.S. CS + Education"][2]["unmodeled"]["MATH 225"] == "credit_mismatch"
    assert rows["B.S. CS + Economics"][1]["selected"] == ["CS 233"]


def test_exact_section_clock_join_and_negative_space(base):
    scope = base["evidence"]["supply"]
    assert (scope["mixed_index_courses"], scope["mixed_index_section_keys"],
            scope["mixed_index_meetings"]) == (4441, 12826, 13627)
    assert (scope["reviewed_section_keys"], scope["reviewed_meetings"]) == (186, 188)
    assert len(scope["removed"]) == 56
    assert scope["undergraduate_section_total"] is None
    assert len(base["sections"]) == 130 and len(base["rooms"]) == 50
    source = defaultdict(list)
    schedule = defaultdict(list)
    for x in meetings(SCHOOL):
        source[x["course"], x["ref"]].append(x)
        if x["room_id"]:
            schedule[x["room_id"]].append(x)
    inventory = {x["room_id"]: x for x in rooms(SCHOOL)}
    retained = set()
    for s in base["sections"]:
        key = s["course"], s["id"]
        retained.add(key)
        row, = source[key]
        assert s["label"] == row["section"] and s["component"] == row["type"]
        assert s["actual_section_limit"] is None and s["registration_verified"] is None
        assert s["required"] and base["published"][s["id"]] == "listed"
        for o in s["options"]:
            clock, = base["patterns"][o["pattern"]]
            assert o["room"] == row["room_id"]
            assert o["capacity"] == inventory[o["room"]]["capacity"] * 3 // 4
            if o["id"] == "listed":
                assert clock == {k: row[k] for k in ("days", "start", "end", "first", "last")}
            else:
                assert o["time_basis"] == "assumed_retime"
                assert not any(overlaps(clock, t) for t in schedule[o["room"]])
                assert (clock["days"], clock["first"], clock["last"]) == (
                    row["days"], row["first"], row["last"])
    assert set(scope["alternatives"]) == {"47044", "47058", "49234"}
    excluded = {(x["course"], x["ref"]) for x in scope["removed"]}
    assert not (retained & excluded)
    assert retained | excluded == {k for k in source if k[0] in scope["retained_by_course"]}
    assert ("CS 225", "72271") in excluded and ("CS 225", "35917") in retained
    assert ("CS 233", "72275") in excluded and ("CS 233", "63733") in retained
    row, = source["CS 225", "35917"]
    rule = read("rules.json")["courses"]["CS 225"]
    for field, value in (("room_id", None), ("first", None), ("clock_status", "arranged"),
                         ("co_requests", ["extra"]), ("section_credits", "3 hours")):
        assert rejection([{**row, field: value}], rule, base["calendar"], inventory)
    assert rejection([row, row], rule, base["calendar"], inventory)


def test_linked_bundles_and_prerequisites_without_full_solve(base):
    assert validate(base)
    model = Instance(base)
    assert not model.excluded
    stats = next(x for x in base["students"] if x["majors"] == ["B.S. Statistics & CS"])
    packages = list(model.bundles(stats, "MATH 241"))
    assert packages and all(len({s.link for s in p}) == 1 and
                            {s.component for s in p} == {"DIS", "LEC"} for p in packages)
    assert len(list(model.bundles(stats, "CS 225"))) == 10
    assert not list(model.bundles({**stats, "completed": []}, "CS 225"))
    assert not list(model.bundles({**stats, "tags": []}, "CS 225"))
    assert all(e[0] != "2026-09-07" and not "2026-11-21" <= e[0] <= "2026-11-29"
               for pos in model.placements.values() for e in pos.events)
    bound = seat_cuts(base)
    assert bound["K_upper"] == base["evidence"]["model_bounds"]["upper_bound_complete"] == 446
    assert bound["cuts"][0]["course"] == "CS 222"


def test_offline_demo_generation_replay_and_rejection(monkeypatch):
    # Only three development profiles are solved. Do not inspect local Git state.
    monkeypatch.setattr(runner, "environment", lambda: {"test": True})
    with TemporaryDirectory(dir=HERE) as root:
        data = Path(root) / "input"
        assert generate("demo", data)["N"] == 3
        assert runner.read(data / "instance.json") == build("demo")
        with pytest.raises(FileExistsError):
            generate("demo", data)
        for mode in ("published", "coverage"):
            dest = Path(root) / mode
            result = run("demo", mode, dest)
            assert result == replay(dest)
            assert result["K"] == result["N"] == 3
            assert result["pass_95"] is None and result["hard_violations"] == 0
            assert result["assumed_retimings"] == []
        path = dest / "instance.json"
        tampered = deepcopy(runner.read(path))
        tampered["students"][0]["max_credits"] += 1
        path.write_text(json.dumps(tampered), encoding="utf8")
        with pytest.raises(ValueError, match="Different inputs"):
            replay(dest)
