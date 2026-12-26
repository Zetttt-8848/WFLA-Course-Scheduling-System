import pytest

from . import yale_studies as y


def test_distinct_catalog_releases_and_unevaluated_capacity():
    d = y.read(y.FILE)
    assert len(y.validate(d)) == len(list(y.progress_rows())) == 6
    old, newer = list(y.bundles())
    assert old["required"] == ["DRST 001a", "DRST 003a", "DRST 005a"]
    assert newer["required"] == ["DRST 0001a", "DRST 0003a", "DRST 0005a"]
    assert newer["catalog_clock"] == old["catalog_clock"] == "HTBA"
    assert old["enrollment"] is newer["enrollment"] is None
    rules = old["rules"]
    assert y.seminar_bounds(120, rules)["weekly_seminar_meetings_at_least"] == 48
    assert y.seminar_bounds(121, rules)["seminar_groups_at_least"] == 27
    assert y.seminar_bounds(0, rules)["seminar_groups_at_least"] == 0
    for invalid in (None, True, "120", -1, 0.5):
        with pytest.raises(ValueError):
            y.seminar_bounds(invalid, rules)
    assert d["controls"]["fall_2024_hp"] == {
        "discussion_groups_by_days": {"MW": 3, "TR": 5},
        "published_seminar_max_places": 120,
        "seminar_meetings_normal_week": 16,
        "seminar_meetings_opening_two_weeks": [11, 13],
    }
    d["facts"]["Fall 2024 H&P"]["section_patterns"][0]["groups"] += 1
    with pytest.raises(ValueError):
        y.controls(d["facts"])


def test_papers_coordinated_but_missing_subjects_remain_unknown():
    d = y.read(y.FILE)
    rows = list(y.paper_rows())
    assert len(rows) == 36
    assert len({r["date"] for r in rows}) == 36
    assert not y.paper_conflicts([r["date"] for r in rows], 1)
    assert y.paper_conflicts(["2024-12-31", "2025-01-03"], 1) == {"2025-W01": 2}
    assert y.paper_conflicts(["2026-02-01", "2026-02-02"], 1) == {}
    missing, = [r for r in rows if r["number"] is None]
    assert missing["date"] == "2024-02-09" and missing["track"] == "Lit"
    assert d["controls"]["papers"]["Spring 2025"]["by_track"]["Phil"] is None
    assert d["controls"]["papers"]["Fall 2024"]["by_track"]["H&P"] is None
    assert d["controls"]["spring_2025_phil_date_weekday_disagreements"] == ["2025-04-10"]
    d["facts"]["Fall 2022"]["paper_deadlines"][0]["date"] = "2022-09-23"
    with pytest.raises(ValueError):
        y.controls(d["facts"])


def test_deadlines_and_unknown_bounds_not_fabricated():
    for malformed in ("20240104", "2024-15-01", "2024-02-30", None):
        with pytest.raises(ValueError):
            y.paper_conflicts([malformed], 1)
    d = y.read(y.FILE)
    d["facts"]["2026–2027 courses"]["Phil"]["time"] = "F 11:35"
    with pytest.raises(ValueError):
        y.validate(d)
