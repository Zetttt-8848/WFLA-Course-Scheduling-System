"""Independent resource claims, contact history and dated travel tests."""
from .recovery_bounds import FIRST, merge, diagnostic, read


def test_merge_refuses_room_teacher_and_load_conflicts():
    teacher = dict(max_sections=2, max_minutes=120, max_daily=120)
    a = ("2026-09-14", 540, 600, "North")
    b = ("2026-09-14", 615, 675, "South")
    one = ((a,), (), ())
    two = ((b,), (), ())
    assert merge(one, two, teacher, {"North": {"South": 15}})
    assert merge(one, two, teacher, {"North": {"South": 16}}) is None
    assert merge(one, two, dict(teacher, max_sections=1), {"North": {"South": 1}}) is None
    assert merge(((), (a,), ()), ((), (a,), ()), teacher, {}) is None
    assert merge(((), (a,), ()), ((), (), (a,)), teacher, {})


def test_extreme_incident():
    archive = read(FIRST)
    unit = next(x for x in archive["units"] if x["name"].endswith(".extreme"))
    result = diagnostic(unit)
    assert result["unconstrained_edits"]["K"] == 0
    assert result["unconstrained_edits"]["edits"] == 20
    assert result["with_edit_ceiling"]["K"] == 0
    assert not result["service_possible_before_timing"]
