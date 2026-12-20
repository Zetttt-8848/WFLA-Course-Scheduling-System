from collections import Counter

from .emory import core_overlaps, core_rules, meetings, metadata, progress_rows
from .emory_source import _span


def test_repeat_rows_and_incomplete_days_not_imputed():
    result = next(progress_rows())["coverage"]
    assert (result["source_rows"], result["courses"], result["listed_course_sections"]) == (57, 34, 55)
    assert result["usable_intervals"] == 47
    assert result["warnings"] == {"weekday_blank": 3, "verify_meridiem": 1, "tbd": 4}
    rows = {r["section_key"]: r for r in meetings()}
    assert len(rows["NBB 499R-1"]["row_tops"]) == 2
    assert rows["NBB 499R-2"]["days"] is None and not rows["NBB 499R-2"]["clock_usable"]
    assert _span("11:30-12:45pm") == ("11:30", "12:45")
    assert rows["NBB 190-1"]["start"] == "22:00" and not rows["NBB 190-1"]["clock_usable"]
    assert Counter(r["as_of"] for r in metadata()["rows"]) == {"2026-03-16": 35, "2026-03-13": 22}
    assert all(r["seat_available"] is None and r["room"] is None for r in rows.values())


def test_aliases_not_independent_seat_supply():
    rows = {r["section_key"]: r for r in meetings()}
    assert set(rows["ANT 317-1"]["alias_candidates"]) == {"NBB 317-1", "PSYC 327-1", "ANT 317-1"}
    assert rows["BIOL 385-1"]["alias_basis"] == "review_abbreviation"
    assert rows["NBB 370-1"]["alias_basis"] is None
    assert all(r["common_seat_pool"] is None for r in rows.values())


def test_recommendation_not_converted_to_prerequisite():
    facts = {r["course"]: r for r in core_rules()}
    assert facts["NBB 201"]["corequisite"] == ["BIOL 141"]
    assert facts["NBB 301"]["required_chemistry_terms"] == 2
    assert "required" not in facts["NBB 302"]
    assert facts["NBB 401W"]["exception"] == "instructor_permission"
    clash, = core_overlaps()
    assert (clash["left"], clash["right"]) == ("NBB 201-1", "NBB 302-1")
    assert clash["simultaneous_enrollment_required"] is None
