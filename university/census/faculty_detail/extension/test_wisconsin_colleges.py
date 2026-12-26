from collections import Counter

import pytest

from . import wisconsin_colleges as m
from .audit import read


def test_school_counts_and_every_campus_cell():
    rows = m.rows()
    amounts, cells = Counter(), Counter()
    for school, standing, credits, count in rows:
        assert school in m.UNITS.values() and standing in m.LEVELS and count > 0
        amounts[school] += count
        cells[standing, credits] += count
    assert [amounts[k] for k in m.UNITS.values()] == [3905, 3721, 2453, 5723, 2344, 17836, 1097, 42]
    assert dict(cells) == {(k, c): v for k, c, v in m.base.rows()}
    assert sum(amounts.values()) == 37121
    assert sum(c * n for _, _, c, n in rows) == 532234
    info, = m.progress_rows()
    assert info["coverage"]["ug_joint_cells"] == len(rows)
    assert info["coverage"]["course_offering_unit"] is None
    assert info["coverage"]["program_codes_without_enrollment"] == 72


def test_pharmacy_and_crosslisted_reporting_scope():
    d = read(m.FILE)
    ph = d["controls"]["PHM"]["standing"]
    assert ph == {"Freshman": None, "Sophomore": None, "Junior": 9, "Senior": 33, "All": 42}
    assert d["programs_ugrd_summer_2026"]["MSN"] == ["AMAJ", "UCRT"]
    assert d["facts"]["PHM"]["Freshman"] == {} and "MSN" not in d["facts"]
    assert "Student+Level=Undergraduate" in d["sources"]["PHM.csv"]["url"]
    assert "Letters+%26+Science" in d["sources"]["L&S.csv"]["url"]


def test_filters_and_pdf_required():
    d = read(m.FILE)
    d["facts"]["BUS"] = d["facts"]["EGR"]
    with pytest.raises(ValueError, match="Cross-unit"):
        m.validate(d)
    d = read(m.FILE)
    d["sources"]["PHM.pdf"]["selected_sha256"] = ""
    with pytest.raises(ValueError):
        m.validate(d)
    d = read(m.FILE)
    d["facts"]["EDU"]["Senior"]["15"] += 1
    with pytest.raises(ValueError):
        m.validate(d)


def test_calibration_retains_unknowns():
    result = m.compare(m.rows())
    assert result["student_unit_level_credit_total_variation"] == "0"
    x = m.compare([(None, "Junior", 14, 5), ("Nursing", None, 15, 2), ("Nursing", "Senior", None, 3)])
    assert x["any_missing"] == 10 and x["missing_unit"] == 5
    assert x["standing_credit_margin"]["either_missing"] == 5
    assert x["student_unit_level_credit_total_variation"] == "1"
    assert x["course_feasibility"] is None
    for h in [[], [("Computer Science", "Junior", 14, 5)], [("Business", "Junior", 14, 5)]*2]:
        with pytest.raises(ValueError):
            m.compare(h)


def test_transfer_between_units_preserves_standing_but_not_joint():
    data = [(None, k, c, n) for k, c, n in m.base.rows()]
    s = m.compare(data)
    assert s["standing_credit_margin"]["total_variation_over_published_histogram"] == "0"
    assert s["student_unit_level_credit_total_variation"] == "1" and s["any_missing"] == 37121

def test_grid_replay_checks_every_table_and_does_not_claim_dictionary(monkeypatch):
    d = read(m.FILE)
    refs = {k: v for k, v in d["sources"].items() if k != "codes"}
    monkeypatch.setattr(m, "_collect_grids", lambda: (d["facts"], refs))
    status = m.replay_grids()
    assert status["live_school_exports"] == 16 and status["live_program_dictionary"] is False
    refs.pop("EGR.pdf")
    with pytest.raises(ValueError):
        m.replay_grids()
