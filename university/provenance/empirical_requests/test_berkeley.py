"""Keep the public experiment outside the campus acceptance gate."""

from decimal import Decimal
from math import comb

import pytest

from . import berkeley as b, berkeley_report, figure_check


def test_two_exhaustive_calculations_agree():
    x = b.load()
    assert b.candidates(x) == figure_check.recompute(x) == (((374, 915),), ((313, 427),), ((232, 366),))
    assert b.calibration(x["figure"])[2] < .005


def test_interval_sensitivity_keeps_alternative_counts():
    x = b.load()
    s = b.derive(x)
    assert all(s["fits"][5] == s["fits"][t] for t in (10, 20, 50))
    assert s["fits"][100][0] == ((372, 910), (374, 915), (376, 920))
    assert s["plotted"] == 1708 and s["selected_a"] == 919
    assert s["residual_control_if_common"] == 1647
    assert s["planned_intervention_gap"] == 122
    assert s["discrepancy"] == 305 and s["course_excess_over_shared_pairs"] == 25
    assert s["odds_visible"] == {"predicted": Decimal("3.976"), "credit": Decimal(".6292")}
    assert round(s["chi2_probabilities"]["mental_stress"], 3) == .078
    assert round(s["chi2_probabilities"]["time_stress"], 3) == .007
    assert s["chi2_probabilities"]["time_mental"] < .001


def test_no_acceptance_or_new_observed_counts():
    row, = b.progress_rows()
    assert row["status"] == "reference_only" and row["evidence_type"] == "real_partial"
    assert all(row[key] is None for key in b.NONE)
    assert row["coverage"]["enrollment_observed"] is False
    assert 1708 not in row["coverage"].values()
    assert berkeley_report.report(b.load()) == berkeley_report.DOC.read_text("utf8")


def test_tail_direction_against_exact_small_coin_counts():
    for n in range(2, 15):
        for k in range(1, n):
            expected = sum(comb(n, i) for i in range(k, n+1)) / 2**n
            assert b._tail(n, k, .5) == pytest.approx(expected, abs=1e-13)


@pytest.mark.parametrize("key,value", [("scope", "campus"), ("school_id", "uci.edu"),
                                       ("K", 1708), ("pass_95", False), ("status", "accepted")])
def test_reject_extrapolation(key, value):
    with pytest.raises(ValueError):
        b.validate({**b.load(), key: value})


def test_reject_inverted_bars_changed_grid_and_counts():
    x = b.load()
    x["figure"]["marks"][0]["bar_bottom"] = 1
    with pytest.raises(ValueError):
        b.validate(x)
    x = b.load()
    x["figure"]["grid_y"][0] += 75_000
    with pytest.raises(ValueError):
        b.candidates(x)
    x = b.load()
    x["design"]["participants"] = 60
    with pytest.raises(ValueError):
        b.validate(x)
    with pytest.raises(ValueError):
        b.candidates(b.load(), 1000)


def test_external_inventory_is_complete_and_unambiguous():
    from .source_check import check_inventory

    sources = b.load()["sources"]
    rows = [f"100644 blob {oid}\t{path}" for path, oid in sources["blobs"].items()]
    check_inventory("\n".join(reversed(rows)), sources)
    for entries in (rows[1:], rows + rows[:1], [rows[0].replace("blob", "tree"), *rows[1:]],
                    rows + ["100644 blob 00\tother"]):
        with pytest.raises(ValueError):
            check_inventory("\n".join(entries), sources)
