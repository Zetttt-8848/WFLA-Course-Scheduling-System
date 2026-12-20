import pytest

from . import bc_current as b


def test_incident_affects_multiple_courses_not_a_per_pair_count():
    d = b.read(b.FILE)
    assert len(b.validate(d)) == len(list(b.progress_rows())) == 2
    issue = d["facts"]["incident"]
    assert issue["affected_at_least"] == 33 and issue["approx_percent_spring_seats"] == 10
    assert issue["actual_seat_denominator"] is issue["students_on_one_side_only"] is None
    linked = list(b.linked_rows())
    assert len(linked) == 9 and sum(x["kind"] == "EQ" for x in linked) == 4
    assert all(row["shared_students"] is None for row in linked)
    assert next(x for x in linked if x["labels"] == ["ARTH1730", "FORM1730"])["pages"] == [47]
    assert d["facts"]["offerings"]["Spring 2026"]["FORM1730"]["requirements"] == [
        "Cultural Diversity", "Social Science"]
    issue["affected_in_example_pair"] = 33
    with pytest.raises(ValueError):
        b.controls(d["facts"])


def test_reported_counts_and_non_comparable_margins():
    d = b.read(b.FILE)
    f, c = d["facts"], d["controls"]
    assert f["annual"]["AY26"]["total"] == [1032, 35715, 35]
    assert all(v == {"detail_minus_published": [0, 0], "mean_over_half_off": []} for v in c["annual"].values())
    assert f["seats"]["summary"]["Spring 2026"]["total"] == [21880, 19949]
    assert c["terms"]["Spring 2026"]["delta_totals"] == [258, 234]
    assert c["terms"]["Fall 2025"]["delta_totals"] == [278, -274]
    assert [v["visible_minus_published"] for v in c["cohort"].values()] == [[-1102, -989], [-950, -849], [0, 0], [0, 0]]
    assert f["cohort"]["2025-2026"]["courses"]["PHIL1088/THEO1088"] == [None, 121, None, 5]
    assert f["cohort"]["2025-2026"]["courses"]["ENGL1009"] == [125, 144, 115, 6]
    f["seats"]["summary"]["Spring 2026"]["Writing"][1] += 1
    with pytest.raises(ValueError):
        b.controls(f)
