import pytest

from . import inspect, stanford
from .common import read


def test_distinct_control_all_years():
    data = read("stanford.edu.json")
    result = inspect("stanford.edu")
    assert len(result["tables"]) == 10
    assert data["facts"]["school"]["2025-26"] == [None, 116, 274, 125, 61, 68, 563, 1188, 65, 2402]
    assert data["facts"]["tenure"]["2025-26"] == [1269, 357, 155, 621, 2402]
    assert [r["school_sum_minus_distinct"] for r in result["tables"]] == [
        20, 25, 25, 23, 24, 25, 59, 59, 59, 58]


def test_double_count_or_zero_imputation_fails():
    year = "2025-26"
    facts = read("stanford.edu.json")["facts"]
    s, t = facts["school"][year], facts["tenure"][year]
    s[0] = 0
    with pytest.raises(ValueError, match="unavailable"):
        stanford.reconcile(year, s, t)
    s[0] = None
    s[-1] = sum(s[1:-1])
    with pytest.raises(ValueError, match="distinct"):
        stanford.reconcile(year, s, t)
