import pytest

from . import berkeley_load as data, berkeley_load_source as source


def test_revisited_gaps_and_nonempty_notes():
    records = list(data.rechecks())
    assert len(records)==38 and sum(v["queried_capacity_gap"] for v in records)==27
    assert {v["ccn"] for v in records if v["has_notes"]} == {"22957","22958","29179"}
    missing = [r for r in records if not r["location_confirmed"]]
    assert len(missing)==15 and all(r["limit"]==47 and not r["has_notes"] for r in missing)
    assert all(r["room_access_verified"] is None and r["source"].startswith("https://classes.berkeley.edu/")
               for r in records)


def test_catalog_ranges_and_clocks_are_not_assumed_equal():
    tiers = {r["course"]:r for r in data.courses()}
    assert tiers["MATH 54"]["usable_outside_interval"] is None
    assert tiers["MATH 54"]["outside_hours_printed"]==(8,7)
    assert tiers["MATH 53"]["usable_outside_interval"]==(7,8)
    assert tiers[data.PHYS]["components"]["LEC"]["usual_weekly_instruction_by_ccn"] == {
        "22957":150,"22958":160}
    assert tiers[data.CS]["catalog_delivery"]==("in_person","online")
    assert all(r["staff_total_hours"] is None for r in tiers.values())
    assert len(list(data.periods()))==161
    result = next(data.progress_rows())["coverage"]["load_reference"]
    assert (result["units"],result["reference_hours_per_week"])==(16,48)
    assert result["one_each_booking_minutes"]==1500
    assert result["one_each_usual_range"]==(1290,1300)
    assert result["actual_workload"] is None


def test_optional_activities_and_changes():
    participation = {x["course"]:x for x in data.participation()}
    assert participation["MATH 53"]["lecture_attendance_required"] is None
    assert participation["MATH 54"]["discussion_attendance_required"] is False
    assert not participation[data.PHYS]["switching_allowed"]
    rules = data.project_rules()
    assert rules["specific_allowed_sizes"]==(2,3) and rules["course_syllabus_size"]==(2,)
    assert not rules["cross_course_team_allowed"] and rules["retakers_only_with_retakers"]
    assert rules["reassignment_due"]<rules["revised_design_due"]
    dates = data.changes()
    assert dates["early_drop"]<dates["regular_add_drop"]<dates["petition_deadline"]
    assert dates["cancellation_reference"]["current_system_behavior_verified"] is None


def test_team_shape_counts_without_student_ids():
    assert list(data.group_shapes(1))==[]
    assert [(r["pairs"],r["triples"]) for r in data.group_shapes(6)]==[(3,0),(0,2)]
    rows = list(data.group_shapes(621))
    assert len(rows)==104 and all(2*r["pairs"]+3*r["triples"]==621 for r in rows)
    assert all(r["bookable_appointments"] is None for r in rows)
    with pytest.raises(ValueError):
        list(data.group_shapes(-1))


def test_workload_reader_does_not_sort_reversed_range():
    assert source.hours("2 to 3 hours of discussion, 8 to 7 hours of outside work") == {
        "DIS":(2,3),"outside":(8,7)}
    assert source.hours("1 hours of the exchange, 3 hours of instructor presentation") == {
        "DIS":(1,1),"LEC":(3,3)}
    with pytest.raises(ValueError):
        source.hours("1 hours of discussion 2 hours of discussion")
