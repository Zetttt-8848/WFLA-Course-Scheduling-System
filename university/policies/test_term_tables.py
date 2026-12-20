from collections import Counter

import pytest

from .term_tables import (IDS, davis_rooms, meetings, nominal_checks, progress_rows,
                          readiness, same_time_groups, sections)


def test_observation_scopes_and_cancellations():
    for r, expected in zip(progress_rows(), ((206, 10, 196, 382, 194), (122, 8, 71, 136, 114), (28, 0, 28, 29, 24))):
        facts = r["coverage"]
        assert tuple(facts[k] for k in ("published_sections", "canceled", "timed_sections",
                                        "timed_intervals", "listed_limits")) == expected
        key = r["school_id"]
        assert len(list(sections(key, include_canceled=True))) == expected[0]
        assert all(not a["canceled"] and a["seat_available"] is None for a in meetings(key))


def test_davis_multirow_registration_and_cap_check():
    rows = list(meetings(IDS[0]))
    assert len(list(davis_rooms())) == 148
    assert sum(bool(r["room_reference"]) for r in rows) == 225
    slots = [r for r in rows if r["class_id"] == "48290"]
    assert [(r["interval_index"], r["days"], r["start"], r["observed_role"]) for r in slots] == [
        (1, "MWF", "13:10", "lecture"), (2, "T", "15:10", "discussion")]
    assert all(r["section_max"] == 50 and r["interval_count"] == 2 for r in slots)
    checks = [r for r in nominal_checks() if r["review"]]
    assert {(r["room"], r["published_sum"], r["room_capacity"]) for r in checks} == {
        ("TLC 2010", 207, 175), ("TLC 3211", 41, 40), ("Olson Hall 158", 90, 74)}
    assert all(r["actual_occupancy"] is None and r["combined_seats_verified"] is None for r in checks)


def test_mra_score_and_exception_are_distinct():
    assert readiness("MAT-021A", total=35, trig=3)["finding"] == "meets_published_scores"
    assert readiness("MAT-021A", total=35, trig=2)["finding"] is None
    assert readiness("MAT-021A", total=35, trig=2, mat12_at_least_c_minus=False)["finding"] == "below_threshold"
    assert readiness("MAT-017A", total=28, mat12_at_least_c_minus=True)["finding"] == "mat12_exception"
    assert readiness("MAT-019A", total=30)["finding"] == "meets_published_scores"
    with pytest.raises(ValueError):
        readiness("MAT-012", total=True)


def test_closed_status_can_coexist_with_positive_display():
    rows = list(sections("jhu.edu"))
    assert Counter(r["status"] for r in rows) == {"Closed": 114}
    assert sum(r["displayed_positive"] is True for r in rows) == 83
    assert all(r["displayed_positive"] is None for r in rows if r["section_max"] < 10)
    duplicate, = [r for r in rows if r["identical_clock_repetitions"]]
    assert (duplicate["course"], duplicate["section"], len(duplicate["groups"])) == ("AS.110.201", "03", 2)


def test_unc_split_rows_and_split_caps():
    rows = list(sections("unc.edu"))
    assert sum(bool(r["split_seats"]) and r["section_max"] is None for r in rows) == 4
    assert [(r["days"], r["start"]) for r in meetings("unc.edu") if r["class_id"] == "2287"] == [
        ("MF", "12:20"), ("TR", "12:30")]
    groups = list(same_time_groups("unc.edu"))
    assert len(groups) == 2 and all(t["common_seat_pool"] is None for t in groups)
