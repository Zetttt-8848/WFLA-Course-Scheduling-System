from fractions import Fraction

import pytest

from . import gatech_credit as m
from .audit import read


def test_census_1_is_qualified_and_military_is_separate():
    t = m.matrix()
    assert t["budget_total"] == ["146649", "131365", "238505", "516519"]
    assert t["separate_military"] == ["508", "285", "0"]
    assert t["student_standing"] is None
    assert t["budget"]["Group 3"] == ["85929", "94924", "205987"]
    assert t["budget"]["Group 4"] == ["114", "0", "0"]
    with pytest.raises(ValueError):
        m.matrix("Fall 2026")
    assert len(list(m.progress_rows())) == 6


def test_selected_course_level():
    assert [m.credit_level(k) for k in (10, 22, 30, 32, 50, 81)] == [
        "Lower", "Lower", "Upper", "Upper", "Grad/Prof", "Grad/Prof"]
    assert all(m.credit_level(k) is None for k in (None, 11, 40, 49))
    for bad in (-1, True, "10", 100):
        with pytest.raises(ValueError):
            m.credit_level(bad)


def test_fall_windows():
    c = m.matrix("Fall 2025 Census 1")
    t = m.matrix("Fall 2025")
    assert c["budget_total"] == ["145730", "127905", "237459.5", "511094.5"]
    assert t["budget_total"] == ["145739", "127905", "239681", "513325"]
    assert t["separate_military"] is None
    d = read(m.FILE)["controls"]
    assert d["fall_2025_all_minus_census1"]["Budget total"] == ["9", "0", "4443/2", "4461/2"]
    assert d["undergraduate_level_budget_hours"]["Fall 2026 Census 1"] == "278014"


def test_fiscal_year_every_cell():
    f = m.matrix("Fiscal Year 2026")
    terms = [m.matrix(t) for t in ["Summer 2025", "Fall 2025", "Spring 2026"]]
    assert f["budget_total"] == ["301133", "284006", "585805", "1170944"]
    for k in f["budget"]:
        for i in range(3):
            assert sum(Fraction(t["budget"][k][i]) for t in terms) == Fraction(f["budget"][k][i])


def test_change_any_scope():
    f = read(m.FILE)["facts"]
    f["C1"]["Fall 2026 Census 1"]["Military"][3] = "0"
    with pytest.raises(ValueError):
        m.controls(f)
    f = read(m.FILE)["facts"]
    f["FY_summary"]["current"] = "1170945"
    with pytest.raises(ValueError):
        m.controls(f)
    f = read(m.FILE)["facts"]
    f["FY"]["Spring 2026"]["Group 1"], f["FY"]["Spring 2026"]["Group 2"] = (
        f["FY"]["Spring 2026"]["Group 2"], f["FY"]["Spring 2026"]["Group 1"])
    with pytest.raises(ValueError, match="Summer"):
        m.controls(f)
