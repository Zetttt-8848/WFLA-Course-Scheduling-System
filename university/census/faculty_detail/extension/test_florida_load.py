import pytest

from . import florida_load as m
from .audit import read


def test_threshold_has_separate_unknown_denominator():
    x = m.load_reference()
    assert sorted(x["fall"]) == [str(t) for t in range(2020, 2026)]
    y = x["fall"]["2025"]
    assert list(y["ug_all_campuses"].values()) == [8440, 22036, 6130, 4127, 376, 41109]
    assert y["pct_resident_baccalaureate_15plus_earned"] == 32 and y["eligible_denominator"] is None
    assert [r["pct_resident_baccalaureate_15plus_earned"] for r in x["fall"].values()] == [29, 27, 27, 29, 30, 32]
    assert len(list(m.progress_rows())) == 17


def test_edition_delta_not_smoothed():
    x = m.load_reference()["annual"]
    assert "2025-26" not in x and x["2020-21"]["course_fte"]["GRAD 1"] == 7871
    assert list(x["2024-25"]["course_fte"].values()) == [15939, 24683, 8457, 7324, 56404]
    assert list(x["2024-25"]["ug_method_pct"].values()) == [34, 9, 0, 2, 55]
    d = read(m.FILE)
    assert d["facts"]["2025"]["course_level_fte"]["2020-21"][2] == 7870
    assert d["controls"]["2026"]["fte_components_minus_total"]["2024-25"] == -1


def test_legacy_scope():
    t = m.load_reference()["legacy"]
    assert t["fall_sections"]["2015"] == 3246 and t["size_pct"]["2015"] == [70, 15, 9, 7]
    assert t["credit_pct"]["2015-16"] == [68, 13, 16, 3]
    assert "2024-25" not in t["credit_pct"]


def test_reject_projections_and_unreported_changes():
    f = read(m.FILE)["facts"]
    f["2026"]["fall_load_pct"]["2026"] = 31
    with pytest.raises(ValueError, match="projected"):
        m._controls(f)
    f = read(m.FILE)["facts"]
    f["2026"]["fall_load_pct"]["2023"] = 31
    with pytest.raises(ValueError, match="Edition"):
        m._controls(f)
    f = read(m.FILE)["facts"]
    f["2026"]["fall_enrollment"]["2025"][0] += 1
    with pytest.raises(ValueError):
        m._controls(f)


def test_selector_separates_goals_and_actuals():
    assert m._historical("ACTUAL 7 6 9 10 11 . . . . . GOALS 11 11 11", "ACTUAL") == [7, 6, 9, 10, 11]
    with pytest.raises(ValueError):
        m._historical("ACTUAL 7 6 9 10 11 12 . . . .", "ACTUAL")
