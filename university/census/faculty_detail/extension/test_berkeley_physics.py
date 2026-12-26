from collections import Counter

import pytest

from . import berkeley_physics as p


def test_lecture_and_component_totals_are_distinct_layers():
    rows = list(p.class_rows())
    assert len(rows) == len({r["class_number"] for r in rows}) == 116
    for component in ("LEC", "LAB", "DIS"):
        group = [r for r in rows if r["kind"] == component]
        assert sum(r["enrolled"] for r in group) == 2327
        assert sum(r["limit"] for r in group) == 2538
    assert all(m["first"] and m["last"] for r in rows for m in r["meetings"])
    assert all(r["effective_capacity"] is None for r in rows)
    assert next(p.progress_rows())["status"] == "reference_only"


def test_only_explicit_example_is_direct_evidence():
    bundles = list(p.conditional_bundles())
    assert Counter(r["mapping_basis"] for r in bundles) == {"explicit_example": 4, "same_digits_extrapolation": 50}
    assert sum(r["observed_lab_registrations"] for r in bundles) == 2327
    assert sum(r["observed_lab_registrations"] for r in bundles if r["mapping_basis"] == "explicit_example") == 186
    assert all(r["assignment_witness"] is None and r["evidence_type"] == "public_simulation" for r in bundles)
    rows = {r["class_number"]: r for r in p.class_rows()}
    for r in bundles:
        assert r["units_once"] == 4 and r["entry"] == r["lab"]
        lab, dis = rows[r["lab"]], rows[r["discussion"]]
        assert lab["lecture_number"] == dis["lecture_number"] == r["lecture"]
        assert lab["section"][:-1] == dis["section"][:-1] and lab["enrolled"] == dis["enrolled"]


def test_numbers_swapped_with_unchanged_margins_are_detected():
    f = p.read(p.FILE)["facts"]
    for x in f["7A-001 panel"]:
        if x["class_number"] in ("23020", "23022"):
            for record in [x, f[x["class_number"]]]:
                record["section"] = {"101B": "102B", "102B": "101B"}[record["section"]]
    with pytest.raises(ValueError, match="Pair totals"):
        p.controls(f)


def test_reject_date_and_report_drift():
    d = p.read(p.FILE)
    d["facts"]["23020"]["meetings"][0]["first"] = None
    with pytest.raises(ValueError, match="Source"):
        p.validate(d)
    d = p.read(p.FILE)
    d["controls"]["pairings"] -= 1
    with pytest.raises(ValueError, match="Unreconciled"):
        p.validate(d)

def test_two_dates_even_if_second_has_no_preposition():
    f = p.read(p.FILE)["facts"]
    assert f["8A-001"]["rules"]["midterm_windows"] == [["2026-10-05", 1140, 1260], ["2026-11-09", 1140, 1260]]
    assert f["8B-002"]["rules"]["midterm_windows"] == [["2026-10-08", 1140, 1260], ["2026-11-12", 1140, 1260]]
    for key in p.URLS:
        a, b = f[key]["rules"]["midterm_windows"]
        assert a[0] < b[0]
    f["8A-001"]["rules"]["midterm_windows"][1][0] = "2026-10-05"
    with pytest.raises(ValueError, match="Midterm"):
        p.controls(f)
