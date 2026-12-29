"""Keep annual counts, double participation and proxy denominators distinct."""

from decimal import Decimal, ROUND_HALF_UP

import pytest

from . import seminar_report as report, seminars as s


def test_participation_overlap_and_annual_scope():
    x = s.load()
    d = s.derive(x)
    assert d["conditional_gaps"] == [76, 121] and d["capacities"] == [1125, 1080]
    assert d["terms"] == 72 and d["observed"] == 827
    assert d["photo_gap"] == 38
    # Explicit overlap enumeration, never a list of actual students.
    outcomes = [462 + 365 - overlap for overlap in range(366)]
    assert (min(outcomes), max(outcomes)) == d["person_interval"]
    for key, minimum in (("unresolved_if_distinct", 1201), ("unresolved_if_twice", 601)):
        assert d[key] == min(max(minimum - n, 0) for n in outcomes)
    assert d["unresolved_if_distinct"] == 374 and d["unresolved_if_twice"] == 0


@pytest.mark.parametrize("n,pct,limits", [
    (1176, 67, (1743, 1768)), (551, 23, (2345, 2448)),
    (1176, 136, (862, 867)), (551, 87, (630, 636)),
])
def test_rounding_inverse(n, pct, limits):
    d = [k for k in range(1, 5000) if (Decimal(100*n)/k).quantize(
        Decimal(1), rounding=ROUND_HALF_UP) == pct]
    assert s.denominator_bounds(n, pct) == limits == (min(d), max(d))


def test_reproducibility_and_reference_status():
    x = s.load()
    assert s.derive(x)["states_unknown"] == 27
    assert report.report(x) == report.DOC.read_text("utf8")
    rows = list(s.progress_rows())
    assert len(rows) == 5 and len({(r["school_id"], r["term"]) for r in rows}) == 5
    assert all(r["status"] == "reference_only" and r["evidence_type"] == "real_partial"
               and all(r[key] is None for key in s.NONE) for r in rows)
    with pytest.raises(ValueError):
        report.verify_cohorts(b"incorrect file", x["stanford"])


@pytest.mark.parametrize("change", ["promote", "pool", "omit", "replace", "unclosed"])
def test_reject_unauthorized_changes(change):
    x = s.load()
    if change == "promote":
        x["N"] = 1201
    elif change == "pool":
        x["princeton"]["term_data"]["2010-spring"][1] = 827
    elif change == "omit":
        x["princeton"]["terms"].pop()
    elif change == "replace":
        x["stanford"]["fall_2012"]["sophomore"][1] = 32
    elif change == "unclosed":
        x["stanford"]["winter_2013"]["closed_as_grouped"][2] = 0
    with pytest.raises(ValueError):
        s.derive(x)
