from collections import Counter
from . import berkeley_catalog as c


def test_citations_and_collisions():
    refs = list(c.sources())
    assert Counter(t["source"] for t in refs)==dict(department=95,catalog=88)
    assert len({r["course"] for r in refs})==138
    assert len({r["url"] for r in refs})==183
    assert Counter(r["assessment"] for r in refs if r["source"]=="department")==dict(
        final_no=27,final_yes=62,alternate_method=6)
    courses = {row["course"]:row for row in c.courses()}
    assert len(courses)==207
    assert len(courses["COMPSCI 61A"]["references"])==2
    assert courses["COMPSCI 61A"]["fixed_units"]==4
    assert courses["EECS 244"]["level"]=="Graduate"
    assert courses["STAT 135"]["catalog_assessment"]=="written_exam"
    assert courses["STAT 135"]["exam_slot"] is None
    assert not courses["COMPSCI 47B"]["timed_keys"]
    assert courses["MATH 51"]["extra_hours_fields"]==["laboratory"]
    assert "discussion" in courses["MATH 51"]["unseen_formats"]
    assert not courses["MATH 51"]["required_package"]


def test_single_course_unit_accounting():
    result = c._units
    observed = [{"units_display":4},{"units_display":4}]
    assert result([{"units":[4,4]}],observed)==(4,"fixed_course_units",[4])
    assert result([],observed)==(None,"section_display_only",[4])
    assert result([{"units":[1,4]}],observed)[1]=="range"
    assert result([{"units":[3,3]}],observed)[1]=="display_outside_catalog_range"
    assert result([{"units":[2,3]},{"units":[3,4]}],[])[1]=="different_source_ranges"
    assert result([{"units":[None,None]}],[])[1]=="missing"


def test_links_preserve_keys_and_level():
    base = list(c.staff.meetings())
    joined = list(c.meetings())
    assert [(x["key"],x["occurrence"]) for x in joined]==[(x["key"],x["occurrence"]) for x in base]
    assert len({x["ccn"] for x in joined if x["ccn"] and x["fixed_units"] is not None})==889
    assert len({x["ccn"] for x in joined if x["ccn"] and x["level"]})==725
    assert all(x["fixed_units"] is None for x in joined if x["course"]=="COMPSCI 198")
    assert all(x["fixed_units"]==4 for x in joined if x["course"]=="ECON 1")
    assert sum(not x["ccn"] for x in joined)==6


def test_keep_outlying_catalog_hours():
    spans = list(c.lecture_spans())
    flags = [x for x in spans if not x["within_one_minute_per_slot"]]
    assert len(spans)==194 and len(flags)==6
    assert len({x["key"] for x in flags})==5
    c110, = [r for r in flags if r["ccn"]=="24702"]
    assert c110["printed_clock_minutes"]==179
    assert c110["catalog_range_minutes"]==[1200,1200]
    assert all(x["actual_instruction_minutes"] is None for x in spans)
