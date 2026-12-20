from copy import deepcopy
from statistics import pstdev, stdev

import pytest

from . import cornell_cohort as c


def test_published_totals_and_nonadditive_samples():
    d = c.read(c.FILE)
    assert len(c.validate(d)) == len(list(c.progress_rows())) == 4
    ug = d["facts"]["study"]["undergraduate"]
    assert (ug["students"], ug["classes"], ug["registrations"], ug["unique_pairs"]) == (
        14811, 4209, 83024, 4582808)
    assert d["facts"]["study"]["liberal_arts"]["median_coenrolled"] is None
    assert d["facts"]["followup"][c.FOLLOW[1]]["registrations"] == 30637
    assert d["controls"]["2019_unique_pairs_followup_minus_study"] == 2
    bounds = d["controls"]["study"]["undergraduate"]
    assert bounds["class_pair_registrations_bounds"] == [200980, 202757]
    assert bounds["mean_unique_peers"] == 618.838431
    assert bounds["extra_occurrences_beyond_unique_bounds"][0] > 0


@pytest.mark.parametrize("sizes", [[1, 1, 1, 1], [10, 7, 4, 2, 1], [5, 6]*10, [27, 33, 35, 202]])
def test_rounded_second_moment_encloses_both_conventions(sizes):
    expected = sum(k*(k-1)//2 for k in sizes)
    for estimator in (stdev, pstdev):
        lo, hi = c.pair_interval(len(sizes), sum(sizes), f"{estimator(sizes):.1f}")
        assert lo <= expected <= hi


def test_invalid_rounding_and_repeated_margin_rejected():
    d = c.read(c.FILE)
    f = deepcopy(d["facts"])
    f["study"]["undergraduate"]["registrations"] += 10000
    with pytest.raises(ValueError):
        c.controls(f)
    f = deepcopy(d["facts"])
    f["followup"]["fall20_all"]["unique_pairs"] += 1
    with pytest.raises(ValueError):
        c.controls(f)
    d["controls"]["study"]["all"]["extra_occurrences_beyond_unique_bounds"][0] += 1
    with pytest.raises(ValueError):
        c.validate(d)
