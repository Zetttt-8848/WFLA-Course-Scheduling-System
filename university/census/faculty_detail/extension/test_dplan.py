import pytest
from . import dplan as dp


def test_dplan_status_and_location_controls():
    d = dp.read(dp.FILE)
    summary = dp.validate(d)
    assert [x["dplan_total"] for x in summary] == [3657, 5061, 4932, 4873]
    assert [x["on_campus"] for x in summary] == [1100, 4319, 4108, 4362]
    assert d["controls"] == {
        "class_lines": 29, "observed_cells": 94, "empty_cells": 22,
        "fall_2025_summary": 4653, "fall_plan_minus_summary": 408, "fall_resident_minus_summary": -334}
    detail = list(dp.iter_counts())
    assert len(detail) == 116 and sum(n is None for _, _, _, n in detail) == 22
    assert all("Total" not in str(r) for r in detail)
    assert sum(n for t, k, _, n in detail if t == "2025-fall" and k == "On Leave (L)" and n is not None) == 302
    assert all(row["status"] == "reference_only" for row in dp.progress_rows())


def test_dplan_preserves_blanks_and_rejects_mixed_scopes():
    f = dp.read(dp.FILE)["facts"]
    x = f["by_plan"]["Exchange Program (X)"]
    assert x["Total"][0] is None
    x["Total"][0] = 0
    with pytest.raises(ValueError, match="Exchange"):
        dp.reconcile(f)
    x["Total"][0] = None
    f["by_location"]["Off-Campus"][1] -= 302
    with pytest.raises(ValueError, match="Off-Campus"):
        dp.reconcile(f)
