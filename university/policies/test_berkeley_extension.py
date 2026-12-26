from collections import Counter

from . import berkeley_extension as x


def test_projected_fields():
    rows = list(x.new_meetings())
    assert len(rows)==120
    assert all(not t["staff_keys"] and t["registration_checked"]=="2026-12-26" for t in rows)
    assert all(t["units_display"]==t["fixed_units"] and t["level"]=="Undergraduate" for t in rows)
    assert not any(set(t) & {"enrolled","waitlisted","open","open_reserved"} for t in rows)
    assert sum(not r["physical_room"] for r in rows if r["pool"]=="physics")==24
    assert sum(not r["physical_room"] for r in rows if r["pool"]=="data")==2
    assert {t["nominal_ceiling"] for t in rows if t["physical_room"]=="Physics Building 251"}=={70}
    combined = list(x.meetings())
    assert len(combined)==len({(r["key"],r["occurrence"]) for r in combined})==1180
    assert len({t["ccn"] for t in combined if t["ccn"]})==1166
    assert len(list(x.staff.rooms(combined)))==195


def test_data_and_markers():
    excluded = list(x.excluded())
    assert Counter(t["reason"] for t in excluded)=={"zero_limit_alias":2,"untimed_shared_marker":2}
    routes = list(x.data_routes())
    assert len(routes)==4 and len({c["marker"] for c in routes})==2
    assert {k["marker"] for k in routes}<={r["ccn"] for r in excluded}
    assert all(not r["complete_time_coverage"] for r in routes)
    assert all(r["rules"]["closed_except"]=="took_CS_61A_midterm_1"
               for r in routes if r["course"]=="DATA C88C")


def test_observed_trios_distinct_from_extrapolations():
    confirmed = list(x.physics_options())
    assert len(confirmed)==4 and all(r["basis"]=="explicit_example" for r in confirmed)
    assert len(list(x.physics_options(include_extrapolated=True)))==54
    joined = list(x.concurrent_math())
    assert len(joined)==4
    conflict, = [r for r in joined if r["lecture_cuts"]]
    assert conflict["math_key"]=="26344" and conflict["physics_course"]=="PHYSICS 7B"
    assert {t["component"] for t in conflict["lecture_cuts"]}=={"LAB","DIS"}
    assert all(t["minutes"]==29 for t in conflict["lecture_cuts"])


def test_calendar_precision():
    default = list(x.fixed_exams())
    all_rows = list(x.fixed_exams(include_tentative=True,include_derived=True))
    assert len(default)==47 and len(all_rows)==57
    assert not any(e["tentative"] or e["derived_day"] for e in default)
    assert {e["date"] for e in all_rows if e["derived_day"]}=={"2026-12-15","2026-12-16"}
    cuts = list(x.exam_cuts())
    assert len(cuts)==6
    assert sum(row["left"]=="cs-161-midterm" for row in cuts)==2
    assert len(list(x.exam_cuts(include_tentative=True,include_derived=True)))==10
