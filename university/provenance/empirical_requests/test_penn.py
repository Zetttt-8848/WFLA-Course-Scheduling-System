"""Fail closed on cross-year conflation or inconsistent snapshots."""

from decimal import Decimal, ROUND_HALF_UP
from itertools import product

import pytest

from . import penn as p, penn_check, penn_report


def test_growth_and_application_limits():
    x = p.load()
    d = p.derive(x)
    a, b = (d["annual"][k] for k in ("2023-24", "2024-25"))
    assert a["applicants_if_two_terms"] == (609, 1217)
    assert b["applicants_if_two_terms"] == (723, 1445)
    assert a["minimum_outside_if_two_terms"] == 326
    assert b["minimum_outside_if_two_terms"] == 420
    assert d["gap"] == 41 and d["combined"] == 36 and d["min_other_if_fixed"] == 14
    assert x["faq"]["stated_maximum"] != x["bicycle"]["places"]


def test_archive_and_report_are_separate():
    d = p.derive(p.load())["annual"]
    assert [d[k]["titles"] for k in sorted(d)] == [14, 18, 18]
    assert [d[k]["places"] for k in sorted(d)] == [13, 14, 15]
    assert [d[k]["archive_only"] for k in sorted(d)] == [["JP", "MG"], ["ES"], []]
    assert all(not v["report_only"] for v in d.values())


def test_year_splits_against_exact_decimal_quantization():
    x = p.load()
    for term in ("2022-23", "2023-24"):
        y = x["years"][term]
        n = y["participants"]
        opts = [[k for k in range(n+1) if (Decimal(100*k)/n).quantize(
            Decimal(z), rounding=ROUND_HALF_UP) == Decimal(z)] for z in y["standing_pct"]]
        d = p.grade_vectors(n, y["standing_pct"])
        assert d["valid"] == [v for v in product(*opts) if sum(v) == n]
        assert d["all_sums"] == sorted({sum(v) for v in product(*opts)})
    assert p.derive(x)["annual"]["2022-23"]["standing"] == {"valid": [], "all_sums": [206]}
    assert p.derive(x)["annual"]["2023-24"]["standing"]["valid"] == [(84, 81, 67, 51)]


def test_report_replay_and_boundaries():
    x = p.load()
    assert penn_report.report(x) == penn_report.DOC.read_text("utf8")
    rows = list(p.progress_rows())
    assert len({v["scenario_id"] for v in rows}) == 4
    assert rows[-1]["term"] == "2025-spring"
    assert all(v["status"] == "reference_only" and v["evidence_type"] == "real_partial"
               and v["school_id"] == "upenn.edu" and all(v[k] is None for k in p.NONE)
               for v in rows)
    with pytest.raises(ValueError):
        penn_check.verify(x, "2023-24", b"new edition")


@pytest.mark.parametrize("change", ["cap", "country", "grade", "promote", "applicants", "repair"])
def test_unapproved_changes(change):
    x = p.load()
    y = x["years"]["2024-25"]
    if change == "cap":
        x["bicycle"]["places"] = x["faq"]["stated_maximum"]
    elif change == "country":
        y["regional_subtotals"]["Europe"][1]["NL"] = 22
    elif change == "grade":
        y["standing"][2] = 90
    elif change == "promote":
        x["K"] = y["participants"]
    elif change == "applicants":
        y["applications"] = 1444
    elif change == "repair":
        x["years"]["2022-23"]["standing_pct"][0] = "24.8"
    with pytest.raises(ValueError):
        p.derive(x)
