"""Sensitivity experiments keep physical approvals and the operational case separate."""
from copy import deepcopy

import pytest

from ..campus.schema import Invalid
from . import duty_expansion as x, duty_expansion_cases as m


def test_raw_grid():
    result = m.miniature()
    assert result["checked"] == 108 and result["budgets"] == 18
    assert result["sufficient"] == [[1, 60, 60]] and result["pass_95"] is None


def test_source_protection_and_budgets():
    original = m.example()
    doc = original[0]
    before = deepcopy(original)
    result = x.explore(*original, 1)[0]
    assert before == original
    assert result["combinations"] == 2 and len(result["cells"]) == 28
    assert result["cells"][0]["K"] == result["cells"][-1]["K"] == 2
    assert result["cells"][-2]["K"] == 3
    assert result["cases"][1]["raises"] == {"T0": [1, 60, 60]}
    assert result["cases"][1]["cost"] == [1, 60, 60]
    assert not result["cases"][0]["raises"]
    assert x.permits(doc, {}) is doc
    trial = x.permits(doc, {"T0": [1, 60, 60]})
    assert trial["teachers"][0]["max_daily"] == 120
    assert trial["teachers"][0]["max_minutes"] == 180
    assert trial["teachers"][1] == doc["teachers"][1]
    assert before == original
    with pytest.raises(Invalid, match="Unknown instructor"):
        x.permits(doc, {"new": [1, 0, 0]})
    with pytest.raises(Invalid, match="nonnegative"):
        x.permits(doc, {"T0": [0, -1, 0]})


def test_no_relaxed_daily_or_edit_limit():
    base = m.example()
    restricted = x.explore(*base, 0)[0]
    assert restricted["rejected_combinations"] == {"edit_limit": 2}
    base[0]["teachers"][0]["max_daily"] = 119
    restricted = x.explore(*base, 1)[0]
    assert restricted["rejected_combinations"] == {"daily_minutes": 1}
    assert all(c["K"] == 2 for c in restricted["cells"])


def test_bound_with_failed_construction_is_unknown():
    only = dict(raises={}, cost=[0, 0, 0], upper=100, valid=False)
    cell = x.conclude([only], 800, 100, (0, 0, 0))
    assert cell["status"] == "unresolved" and cell["K"] is None
    assert cell["pass_95"] is None
    low = x.conclude([dict(only, upper=94)], 800, 100, (0, 0, 0))
    assert low["status"] == "upper_below_target" and low["K"] is None


def test_no_partial_proof():
    with pytest.raises(TimeoutError):
        x.explore(*m.example(), 1, seconds=0)
    with pytest.raises(Invalid, match="Too many"):
        x.explore(*m.example(), 1, limit=1)
