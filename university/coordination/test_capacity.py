"""One-seat thresholds and physically fixed control conditions."""
from copy import deepcopy

import pytest

from ..campus.schema import Invalid
from .capacity import ARCHIVE, alternatives, baseline, budget, check_change, read, rows, trial
from .fixtures import STRESS, stress


def test_capacity_matrix():
    archive = read(ARCHIVE)
    assert len(list(rows())) == 12
    for n in STRESS:
        data = {x["scenario"]: x for x in archive["results"] if x["N"] == n}
        assert set(data) == set(alternatives(n))
        b, target = 94 * n // 100, 95 * n // 100
        assert data["authorization_only"]["K"] == data["physical_only"]["K"] == b
        assert data["one_short"]["K"] == target - 1 and not data["one_short"]["raw_arithmetic"]
        assert data["critical"]["K"] == target and data["critical"]["raw_arithmetic"]
        assert all(not x["removed"] and x["upper"] == x["K"] and x["pass_95"] is None
                   and x["within_budget"] for x in data.values())
        assert len({x["demand_hash"] for x in data.values()}) == 1


def test_authorization_tamper():
    d = stress(1000)
    changed = deepcopy(budget(d, "critical", 950, 950))
    changed["teachers"][0]["id"] = "other"
    with pytest.raises(Invalid):
        check_change(d, changed, "critical", 950, 950)
    bad = deepcopy(next(r for r in read(ARCHIVE)["results"] if r["scenario"] == "critical"))
    bad["added"].pop()
    with pytest.raises(Invalid):
        trial(baseline(1000), "critical", bad)
