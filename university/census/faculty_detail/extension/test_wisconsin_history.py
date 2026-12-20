import pytest
from . import wisconsin_history as w


def test_cohorts_enrollment_vs_completion():
    doc = w.read(w.FILE)
    a, b = w.validate(doc)
    assert a["basis"] == "reported_group_enrollment" and a["first_year_group"] == 15
    assert b["basis"] == "reported_completion" and b["first_year_group"] == 20
    assert len(list(w.progress_rows())) == 2
    rows = list(w.pair_rows())
    assert len(rows) == 6 and all(row["independent_pair_total"] is None for row in rows)
    assert {x for row in rows[:3] for x in (row["course1"], row["course2"])} == {
        "Educational Policy Studies 150", "American Indian Studies 301", "Environmental Studies 126"}
    assert all(row["course1"] is row["course2"] is None for row in rows[3:])
    assert doc["facts"]["Fall 2020"]["main_weekly_meetings"] == 2
    assert doc["controls"]["Fall 2024"]["implied_group_pair_occurrences"] == 60
    doc["controls"]["Fall 2024"]["all_students_sharing_all_three"] = 20
    with pytest.raises(ValueError):
        w.validate(doc)


def test_caption_and_three_labels_required():
    with pytest.raises(ValueError):
        w.verify_psych("Fall 2024")
