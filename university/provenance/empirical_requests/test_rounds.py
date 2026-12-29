"""Cross-check the conditional calculations without importing any PDF reader."""

from collections import defaultdict
from fractions import Fraction
from itertools import product
from math import comb

import pytest

from . import rounds as r, round_check, round_report


def test_all_small_boundaries_by_enumeration():
    for people in range(1, 5):
        for limit in range(2, 6):
            for threshold in range(2, limit+1):
                possible = defaultdict(set)
                for counts in product(range(1, limit+1), repeat=people):
                    possible[sum(counts)].add(sum(k >= threshold for k in counts))
                for total, values in possible.items():
                    low, high = r.count_bounds(people, total, limit, threshold)
                    assert set(range(low, high+1)) == values


def test_nominal_scale_witnesses_have_equal_volume():
    for hist in ({3: 3333, 5: 1, 6: 1666}, {4: 5000}):
        assert sum(hist.values()) == 5000
        assert sum(k*n for k, n in hist.items()) == 20000
    assert r.count_bounds(5000, 20000, 6, 4) == (1667, 5000)
    assert r.count_bounds(5000, 20000, 6, 6) == (0, 3000)
    with pytest.raises(ValueError):
        r.count_bounds(5000, 20000, 3, 3)


def test_rank_crossings_against_product_formula():
    for y, t in product(range(1, 5), range(1, 11)):
        total, reversed_pairs = r.priority_pairs(y, t)
        assert total == comb(y*t, 2)
        assert reversed_pairs == comb(y, 2) * comb(t, 2)
    assert r.derive(r.load())["rank_test"] == (276, 90)


def test_queue_and_load_bounds():
    d = r.derive(r.load())
    assert d["min_net_exit"] == 26 and d["min_decline"] == Fraction(26, 31)
    assert d["load"] == Fraction(301, 100)
    for m in (2, 8, 103, 2501):
        n, low, high = r.load_examples(m)
        for counts in (low, high):
            assert sum(counts) == n
            assert [(200*k+n)//(2*n) for k in counts] == [7, 85, 8]
        a, b = d["endpoints"]
        assert 3 + Fraction(low[2]-low[0], n) == a + Fraction(1, n)
        assert 3 + Fraction(high[2]-high[0], n) == b - Fraction(1, n)


def test_check_ignores_scripted_labels():
    round_check.check("<p>rank <b>ten</b> courses</p>", ["rank ten courses"])
    with pytest.raises(ValueError):
        round_check.check("<p>rank six</p><script>rank ten</script>", ["rank ten"])


def test_keep_examples_and_inferred_totals_out_of_progress():
    assert round_report.report(r.load()) == round_report.DOC.read_text("utf8")
    rows = list(r.progress_rows())
    assert [v["school_id"] for v in rows] == ["uchicago.edu", "dartmouth.edu"]
    for v in rows:
        assert v["status"] == "reference_only" and v["evidence_type"] == "real_partial"
        assert all(v[k] is None for k in r.NONE)
        assert not set(v["coverage"].values()).intersection({90, 276, 1667, 26})


@pytest.mark.parametrize("change", ["scope", "percent", "time", "repair", "cap"])
def test_drift_fails_closed(change):
    x = r.load()
    if change == "scope":
        x["pass_95"] = False
    elif change == "percent":
        x["dartmouth"]["course_load_whole_percent"]["2"] = 6
    elif change == "time":
        x["chicago"]["bid_week"] = 9
    elif change == "repair":
        x["dartmouth"]["govt5"]["early_queue_strictly_above"] = 31
    elif change == "cap":
        x["chicago"]["historical_max_bids"] = 10
    with pytest.raises(ValueError):
        r.derive(x)
