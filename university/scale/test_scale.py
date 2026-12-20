"""Only the Caltech development profile and hand-sized derivatives are solved here."""
from __future__ import annotations

from collections import Counter, defaultdict
from copy import deepcopy
from itertools import product
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

from .audit import audit, limits
from .model import HERE, NONDEGREE, SPEC, UNDECLARED, build, manifest, margins, read, roster, schools
from .runner import checked, progress_rows, publish, registration, replay, run
from .solver import solve

DEV = "caltech.edu"


@pytest.fixture(scope="module")
def cases():
    assert DEV in schools("development")
    result = {}
    for scenario in ("normal", "lab_tight"):
        doc = checked(DEV, scenario)
        frozen = manifest(doc)
        plan, log = solve(doc, frozen)
        result[scenario] = (doc, frozen, plan, log, audit(doc, plan))
    return result


def test_source_registry_metadata_only():
    assert registration() == read("registry.json")
    assert DEV not in schools("transfer")
    assert set(schools()) == set(schools("development")) | set(schools("transfer"))
    assert not set(schools("development")) & set(schools("transfer"))
    with pytest.raises(ValueError):
        build("invalid.edu")
    with pytest.raises(ValueError):
        build(DEV, "unregistered")


def test_nominal_margins_have_separate_units(cases):
    doc, frozen, _, _, _ = cases["normal"]
    m = doc["margins"]
    assert frozen["N"] == 987 and frozen["actual_N"] is None and frozen["pass_95"] is None
    assert doc["source"]["ipeds"]["fields"]["undergraduates"] == "EFUG"
    assert m["double_major"] > 0 and m["memberships"] == 987 + m["double_major"]
    assert m["enrollment_delta"] == 0 and not any(x["delta"] for x in m["strata"].values())
    assert m["labels_in_requests"] == m["directory_labels"] == 26
    assert sum(x["main"] for x in m["programs"].values()) == 987
    assert sum(x["second"] for x in m["programs"].values()) == m["double_major"]
    assert all(x["difference_from_observed"] is None for x in m["programs"].values())
    assert {p["year"] for p in doc["students"]} == {1, 2, 3, 4, 5}
    assert {p["pace"] for p in doc["students"]} == {"regular", "co-op", "nonstandard"}
    assert m["programs"][UNDECLARED]["main"] > 0
    assert sum(p["stage"] == "transfer_in" for p in doc["students"]) == 10
    # Explicit miniature source with non-degree requests. No observed data are edited.
    src = deepcopy(doc["source"])
    src["counts"] = {"first_time": 10, "continuing": 10, "transfer_in": 2, "non_seeking": 3}
    src["N"] = sum(src["counts"].values())
    m = margins(src, roster(src))
    assert m["programs"][NONDEGREE]["main"] == 3 and m["enrollment_delta"] == 0


def test_two_arms_keep_every_request_and_every_low_group(cases):
    assert cases["normal"][1]["demand_hash"] == cases["lab_tight"][1]["demand_hash"]
    assert cases["normal"][1]["input_hash"] != cases["lab_tight"][1]["input_hash"]
    for doc, frozen, plan, log, review in cases.values():
        assert review["valid"] and review["pass_95"] is None
        assert review["K"] == log["K"] == sum(bool(x) for x in plan["assignments"])
        assert len(review["outcomes"]) == len(plan["assignments"]) == frozen["N"]
        assert sum(review["occupied_by_section"]) == review["K"] * 4
        assert review["preferred"] + review["alternatives"] == review["K"]
        assert 0 < review["shared_teachers"] <= review["teachers"] <= len(doc["staff"])
        assert 0 < review["shared_rooms"] <= review["rooms"] <= len(doc["rooms"])
        assert review["counts"]["no_time_compatible_bundle"] > 0
        assert review["groups_below"] == sum(g["K"] * 100 < 95 * g["N"] for g in review["groups"])
        for g in review["groups"]:
            assert sum(g["reasons"].values()) + g["K"] == g["N"]
        assert sum(g["N"] for g in review["groups"] if g["group"][0] == "year") == frozen["N"]
        assert sum(g["N"] for g in review["groups"] if g["group"][0] == "major") == (
            doc["margins"]["memberships"])
    upper = cases["lab_tight"][4]["bounds"]
    assert upper["below_95_proved_by_rooms"]
    assert upper["minimum_additional_lab_seats_lower_bound"] == 74
    assert upper["minimum_additional_lab_sections_lower_bound"] == 4
    assert upper["minimum_additional_lab_rooms_lower_bound"] == 2


def test_tiny_integer_master_agrees_with_enumeration(cases):
    doc = deepcopy(cases["normal"][0])
    doc["students"] = doc["students"][:4]
    doc["source"]["N"] = 4
    for p in doc["students"]:
        p.update(ready=True, band=0, preferred=0, alternate=True, blocked=None)
    for r in list(doc["rooms"]):
        if doc["rooms"][r]["family"] == "lab":
            if r == "R-lab-0":
                doc["rooms"][r]["capacity"] = 1
            else:
                del doc["rooms"][r]
    for pool in doc["pools"].values():
        if pool["role"] == "lab":
            pool["seats"] = 1
    # Two alternative linked tracks. Each has one lab seat. Track 1 reaches
    # elective 0, while track 0 reaches elective 1 after crossing the campus.
    best = max((sum(i >= 0 for i in path), path.count(1)) for path in product((-1, 0, 1), repeat=4)
               if path.count(0) <= 1 and path.count(1) <= 1)
    plan, log = solve(doc, manifest(doc))
    a = audit(doc, plan)
    assert log["status"] == "OPTIMAL" and a["valid"]
    assert (a["K"], a["preferred"]) == best == (2, 1)
    assert limits(doc)["K_upper"] == 2


def test_reject_collisions_overbooking_missing_components_and_bad_ledger(cases):
    doc, _, plan, _, _ = cases["normal"]
    same = defaultdict(list)
    for sec in plan["sections"]:
        same[sec["slot"]].append(sec["id"] - 1)
    a, b = same["A"][:2]
    for field, expected in [("room", "room_collision"), ("teacher", "teacher_collision_or_travel")]:
        altered = deepcopy(plan)
        altered["sections"][b][field] = altered["sections"][a][field]
        review = audit(doc, altered)
        assert review["K"] is None and any(x[0] == expected for x in review["errors"])
    altered = deepcopy(plan)
    altered["sections"][0]["capacity"] += 1
    assert not audit(doc, altered)["valid"]
    altered = deepcopy(plan)
    altered["assignments"].pop()
    assert not audit(doc, altered)["valid"]
    altered = deepcopy(plan)
    next(x for x in altered["assignments"] if x).pop()
    assert not audit(doc, altered)["valid"]
    # Copy a compatible path to enough students to exceed the same section's seats.
    altered = deepcopy(plan)
    source = next(x for x in altered["assignments"] if x)
    changed = deepcopy(doc)
    for p, row in zip(changed["students"], altered["assignments"]):
        p.update(preferred=0, alternate=True, blocked=None, ready=True,
                 band=doc["pools"][plan["sections"][source[1]-1]["pool"]]["band"])
        row[:] = source
    review = audit(changed, altered)
    assert not review["valid"] and any(x[0] == "empty_or_overfull_section" for x in review["errors"])
    assert audit(doc, None)["hard_violations"] is None


def test_independent_chronology_and_link_checks(cases):
    doc, _, plan, _, _ = cases["normal"]
    changed = deepcopy(doc)
    changed["travel"] = 2000
    changed["slots"]["B"][0] = "MW"
    assert not audit(changed, plan)["valid"]
    rows = plan["sections"]
    for i, path in enumerate(plan["assignments"]):
        if not path:
            continue
        start = doc["pools"][rows[path[2]-1]["pool"]]
        other = next((s for s in rows if doc["pools"][s["pool"]]["role"] == "lab" and
                      doc["pools"][s["pool"]]["band"] == start["band"] and
                      doc["pools"][s["pool"]]["track"] != start["track"]), None)
        if other:
            changed = deepcopy(plan)
            changed["assignments"][i][2] = other["id"]
            assert audit(doc, changed)["errors"][0][0] == "linked_path"
            return
    pytest.fail("Expected another lab track on the development fixture")


def test_compact_round_trip_individual_counts_and_tampering():
    with TemporaryDirectory(dir=HERE) as tmp:
        unit = Path(tmp) / "local"
        dest = Path(tmp) / "public" / DEV / "normal.json"
        report = run(DEV, "normal", unit)
        assert report == publish(unit, dest) == replay(dest)
        assert dest.stat().st_size < 750_000
        detail = replay(dest, details=True)
        assert detail["input"] == build(DEV) and detail["summary"]["K"] == report["K"]
        assert Counter(detail["ledger"]["audit"]["outcomes"]) == report["counts"]
        progress, = progress_rows(Path(tmp) / "public", split="development", verify=True)
        assert progress["K"] == report["K"] and progress["pass_95"] is None
        with pytest.raises(FileExistsError):
            run(DEV, "normal", unit)
        tampered = json.loads(dest.read_text("utf8"))
        tampered["run"]["summary"]["K"] += 1
        dest.write_text(json.dumps(tampered), encoding="utf8")
        with pytest.raises(ValueError, match="summary mismatch"):
            replay(dest)
