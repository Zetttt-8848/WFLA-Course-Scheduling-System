from collections import Counter

import pytest

from . import berkeley_eecs as s


def test_ccns_join_previous_timetable_without_treating_markers_as_sessions():
    rows = list(s.class_rows())
    assert len(rows) == len({r["class_number"] for r in rows}) == 369
    assert Counter(r["review"] for r in rows) == {"reported_clock": 352, "review_999": 17}
    changed = [r for r in rows if r["timetable_differences"]]
    assert [r["class_number"] for r in changed] == ["29603"]
    assert changed[0]["meetings"][0]["start"] == 0 and changed[0]["usable_clock"] is None
    assert all(r["usable_clock"] is None and r["actual_student_assignments"] is None
               for r in rows if r["review"] == "review_999")
    assert sum(bool(r["meetings"]) and bool(r["meetings"][0]["first"]) for r in rows) == 19


def test_historical_and_new_values_are_separate():
    rows = {r["class_number"]: r for r in s.class_rows()}
    assert len([r for r in rows.values() if r["prior_index"]]) == 9
    assert rows["29147"]["prior_index"]["indexed_limit"] == 1400
    assert rows["29147"]["limit"] == 1750
    assert rows["29182"]["prior_index"]["indexed_limit"] == 0
    assert rows["29182"]["limit"] == 60
    assert rows["29182"]["timetable_band"] == "graduate"
    assert rows["34845"]["limit"] == 0 and rows["34845"]["open"] == -1
    assert rows["34231"]["effective_capacity"] is None
    assert next(s.progress_rows())["coverage"]["catalog_bands"]["upper"]["enrolled"] == 2078


def test_category_counts_are_not_necessarily_additive():
    d = s.read(s.FILE)
    assert d["controls"]["open_categories_minus_total_open"] == {"29179": 0, "30514": 0, "29182": 4, "30616": 0}
    cases = d["facts"]["COMPSCI 61B"]["open_categories"]
    assert cases[0] == {"reserved_for": None, "open_count": 178}
    assert cases[1]["open_count"] == 1 and "New Transfer" in cases[1]["reserved_for"]
    assert d["facts"]["COMPSCI 61B"]["open"] == 179


def test_component_level_checks():
    d = s.read(s.FILE)
    controls = d["controls"]["component_reconciliation"]
    assert controls["COMPSCI C182"]["DIS"]["child_sum_minus_parent"]["enrolled"] == -204
    for group in controls["COMPSCI 61A"].values():
        assert group["review_999"]["enrolled"] == 1465
        assert group["other"]["enrolled"] == 0
    assert controls["ELENG 117B"]["LAB"]["other"]["enrolled"] == 7
    d["facts"]["34845"]["open"] = 0
    with pytest.raises(ValueError, match="Child"):
        s.validate(d)
    with pytest.raises(ValueError, match="disagree"):
        s.controls(d["facts"])
