import pytest

from . import bu, inspect
from .common import read


def test_bu_three_controls_and_rounding():
    data = read("bu.edu.json")
    assert len(inspect("bu.edu")["tables"]) == 2
    assert data["balance"]["2024-11"]["school_fte_sum_minus_reported"] == 2
    assert data["balance"]["2025-11"]["campus_fte_sum_minus_reported"] == 1
    old, new = (data["facts"][k] for k in bu.URLS)
    assert old["by_school"]["CELOP"] == [None] * 4
    assert new["by_school"]["CDS"] == [24, 14, 38, 27]
    assert new["full_time_by_rank"]["TOTAL"] == [1782, 1652, 0, 3434]
    assert new["by_campus"]["Full-Time"] == [1782, 1652, None, 3434]
    new["by_school"]["MED"][1] += 1
    with pytest.raises(ValueError):
        bu.reconcile(new)
    old["by_campus"]["FTE"][0] += 5
    with pytest.raises(ValueError, match="FTE"):
        bu.reconcile(old)


def test_bu_check_rank_against_full_time_only():
    d = read("bu.edu.json")["facts"]["2025-11"]
    row = d["full_time_by_rank"]["Other"]
    row[0] -= 1
    row[1] += 1
    with pytest.raises(ValueError, match="rank"):
        bu.reconcile(d)
