"""The raw campus checker supplies ground truth for the small teaching relaxations."""
from copy import deepcopy

import pytest

from ..campus.schema import Invalid
from . import duty, duty_cases, duty_study


@pytest.fixture(scope="module")
def small():
    return {r["name"]: r for r in duty_cases.exhaustive()}


def test_all_enrollments(small):
    assert len(small) == 14 and sum(x["candidates"] for x in small.values()) == 696
    for row in small.values():
        assert row["pass_95"] is None and 0 < row["valid"] <= row["candidates"]
        assert row["layers"] == sorted(row["layers"], reverse=True)
        assert row["layers"][-1] >= row["K"]
    assert small["short"]["K"] == 2 < small["short"]["layers"][-1]
    assert small["linked"]["K"] == small["alternative"]["K"] == 3


def test_staff_bottlenecks(small):
    assert small["collision"]["layers"] == [3, 3, 3, 2]
    assert small["term"]["layers"] == [3, 2, 2, 2]
    for key in ("daily", "weekly"):
        assert small[key]["layers"] == [3, 3, 2, 2]
    for key in ("sections", "history"):
        assert small[key]["layers"] == [2, 2, 2, 2]
        assert small[key]["min_extra"] == 1
    assert small["cancellation"]["min_extra"] is None


def test_unavoidable_alternatives_and_explicit_lock():
    doc = duty_cases.sharing("alternative")
    p = doc["students"][0]
    damaged = {s["id"] for s in doc["sections"]}
    assert not duty.unavoidable(doc, {p["id"]}, damaged)[p["id"]]
    p["locked_sections"] = ["S-X"]
    assert duty.unavoidable(doc, {p["id"]}, damaged)[p["id"]] == {"S-X"}
    with pytest.raises(Invalid, match="existing full award"):
        duty.unavoidable(doc, {p["id"]}, damaged, {"assignments": {p["id"]: {}}})
    del p["locked_sections"]
    p["requests"][0]["count"] = 2
    assert duty.unavoidable(doc, {p["id"]}, damaged)[p["id"]] == damaged
    p["requests"][0]["mandatory"] = False
    assert not duty.unavoidable(doc, {p["id"]}, damaged)[p["id"]]


def test_exact_limits_and_source_immutability():
    doc = duty_cases.sharing("collision")
    copy = deepcopy(doc)
    damaged = {s["id"] for s in doc["sections"]}
    affected = {p["id"] for p in doc["students"]}
    with pytest.raises(Invalid, match="Too many"):
        duty.upper(doc, affected, damaged, limit=1)
    with pytest.raises(TimeoutError):
        duty.upper(doc, affected, damaged, seconds=0)
    with pytest.raises(Invalid, match="Empty affected"):
        duty.upper(doc, set(), damaged)
    assert copy == doc


def test_historical_grid_identity():
    reg = duty_study.registration()
    assert reg["units"] == [f"{n}-{k}" for n in (800, 4000, 10000, 50000) for k in (1, 2)]
    assert reg["workers"] == 1 and reg["pass_95"] is None
    assert reg["id"] == "coordination-duty-1" and reg["maximum"] == 250000
