import os

import pytest

from . import torrey_enrollment as te


def test_distinct_phase_caps_and_waitlist_units():
    def probe(phase, booked, waiting, request, **kwargs):
        return te.budget(phase, booked=booked, waiting=waiting, request=request, **kwargs)
    assert probe("first", 7.5, 0, 4)["standard_budget_passed"]
    assert not probe("first", 7, 0, 4, action="join_queue")["standard_budget_passed"]
    assert not probe("first", 7, 1, 1)["standard_budget_passed"]
    assert probe("second", 11.5, 4, 4, action="join_queue")["standard_budget_passed"]
    assert probe("second", 12, 4, 4)["over_by"] == .5
    assert probe("instruction", 14, 4, 4)["standard_budget_passed"]
    assert probe("instruction", 19, 0, 4)["permission"] is None
    assert "cse_waitlisted_course_exception_not_approved" in probe(
        "instruction", 19, 0, 4, cse_with_queue=True)["flags"]
    for invalid in (True, "4", -1, float("nan"), float("inf")):
        with pytest.raises(ValueError):
            probe("second", invalid, 1, 1)
    with pytest.raises(ValueError):
        probe("third", 4, 0, 4)
    with pytest.raises(ValueError):
        probe("second", 8, 0, 4, action="promotion")


def test_published_routes_are_not_interchangeable():
    data = te.summary()
    assert data["first_instruction"] == "2026-09-24"
    assert data["if_legacy_rule_applied_to_projected_dates"] == "2026-10-14"
    assert data["current_tss_day_15_rule"] is None
    channels = {r["population"]:r["channel"] for r in data["math_routes"]}
    assert channels == {"ucsd":"TSS", "uceap":"TSS", "concurrent":"Kuali", "cross":"application_form"}
    assert next(te.progress_rows())["coverage"] == data


def test_extra_registration_never_adds_physical_seats():
    row = dict(course="demo", id="demo", group="001", section="001-000-LE",
               source="demo", building="demo", room="000")
    hall = dict(kind="Lecture Hall", capacity=115, room_id="demo", source="demo")
    example = te._bounds(row, hall, alias=False, requested=True)
    assert example["nominal_physical_seats"] == example["scenario"]["physical_seats"] == 115
    assert example["scenario"]["illustrative_temporary_registration"] == 126
    assert example["scenario"]["required_reduction_if_filled"] == 11
    assert example["scenario"]["approved"] is example["registration_limit"] is None
    for room, requested in ((None, True), (hall, False), (dict(hall, kind="Classroom"),True)):
        assert te._bounds(row, room, alias=False, requested=requested)["scenario"] is None


@pytest.mark.skipif(not os.getenv("WFLA_UCSD_MATH_CSV"), reason="Optional approved P50 projection")
def test_p50_hall_subset_and_alias():
    path = os.environ["WFLA_UCSD_MATH_CSV"]
    rows = list(te.limits(path))
    assert len(rows) == len({r["id"] for r in rows}) == 74
    assert all(r["scenario"] is r["seat_available"] is None for r in rows)
    for include_leddn, expected in ((False,(48,26,11255,1106,0)), (True,(54,28,12551,1232,6))):
        report = te.audit(path,include_leddn=include_leddn)
        assert report["room_types"]["Classroom"] == 16
        assert (report["lectures_in_halls"], report["courses_in_halls"],
                report["hall_seats_summed_by_lecture"],
                report["illustrative_excess_if_all_approved_and_filled"],
                report["candidate_aliases"]) == expected
        assert report["actual_extra_registrations"] is report["approval_count"] is None
    with pytest.raises(ValueError):
        list(te.limits(path, assume_approval="true"))
