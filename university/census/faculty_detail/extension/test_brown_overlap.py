import pytest
from . import brown_overlap as b


def test_no_cs_overlap_despite_matching_margins():
    d = b.read(b.FILE)
    assert b.validate(d)[0]["count_matches"] == 13
    assert len(list(b.progress_rows())) == 1
    c = d["controls"]
    assert (c["displayed_total"], c["compatible_with_displayed_total"]) == (808, 0)
    assert c["necessary_intersection_only"] == [1037, 1046]
    assert c["shared_denominator_confirmed"] is None and c["pair_counts"] is None
    c["shared_denominator_confirmed"] = 1040
    with pytest.raises(ValueError):
        b.validate(d)


def test_nearest_integer_percent_interval_includes_ties():
    for n, pct in [(645, 62), (100, 100), (49, 25), (23, 50), (1, 1)]:
        compatible = [d for d in range(n, 200*n+1) if abs(200*n - 2*pct*d) <= d]
        assert b.compatible_range(n, pct) == [compatible[0], compatible[-1]]
    with pytest.raises(ValueError):
        b.compatible_range(20, 0)
    f = b.read(b.FILE)["facts"]
    f["MATH0520"]["cs_count"] += 1
    with pytest.raises(ValueError):
        b.reconcile(f)
