from datetime import date
from io import StringIO
import json

import pytest

from . import _clock
from .michigan import (changes, exam_for, meetings, metadata, pathway_coverage, progress_rows,
                       required_links, rules, sections, waitlist_policy)
from .michigan_csv import extract


def test_snapshots_color_key_and_split_lines():
    assert changes() == dict(added=["40343"], absent=["11085"], revised=[], unchanged=74)
    assert len(list(sections("2026-04-30"))) == 75
    facts = next(progress_rows())["coverage"]
    assert (facts["courses"], facts["classes"], facts["intervals"]) == (29, 75, 76)
    assert facts["labels"] == dict(auto_from_linked_discussion=6, partner_department=16, unmarked=53)
    chem = [r for r in meetings() if r["class_id"] == "10754"]
    assert [(r["days"], r["start"], r["end"]) for r in chem] == [
        ("MW", "10:00", "11:00"), ("F", "10:00", "12:00")]
    assert all(r["intervals_in_class"] == 2 for r in chem)
    assert next(r for r in meetings() if r["class_id"] == "23093")["days"] == "MTWRF"
    assert next(r for r in meetings() if r["class_id"] == "40343")["mode_code"] is None
    assert all(r["section_max"] is None and r["seat_available"] is None and r["linked_class_id"] is None
               and r["room"] is None and r["first"] is None for r in meetings())
    assert all(x["source"] in rules()["sources"] for x in rules()["rules"])
    assert all(x["http_status"] == 403 and not x["content_read"] for x in rules()["attempts"])


def test_scope_of_auto_discussion_and_plan():
    one, = [x for x in required_links() if x["course"] == "ECON 101"]
    assert one["automatic_class"] == "19162" and one["published_candidates"] == ["19163"]
    assert one["linked_class_id"] is None and one["legend_page"] == 3
    plan = list(pathway_coverage())
    assert len(plan) == 14
    assert {x["course"]: x["components"] for x in plan if x["components"]} == {
        "MATH 115": {"LEC": 6}, "MATH 116": {"LEC": 2},
        "ECON 101": {"LEC": 1, "DIS": 1}, "STATS 250": {"LAB": 1}}
    assert all(x["verified_bundles"] is None for x in plan)
    assert sum(x["special_exam_entries"] for x in plan) == 5


def test_exam_template_vs_special_and_permission():
    exams = metadata()["exams"]
    assert len({(s["day"], s["begins"]) for s in exams["regular"]}) == 38
    assert len(exams["special"]) == 104 and sum(x["alternate"] for x in exams["special"]) == 3
    for s in exams["regular"] + exams["special"]:
        assert date.fromisoformat(s["date"]).month == 12
        _clock(s["start"], s["end"])
    result = exam_for("ECON 101", first_meeting="M", begins="13:00", component="LEC")
    assert result["basis"] == "regular_template" and result["confirmed_exam"] is None
    assert result["candidates"][0]["date"] == "2026-12-15" and result["candidates"][0]["start"] == "16:00"
    for slot, role in (("17:00", "LEC"), ("13:00", "DIS")):
        assert not exam_for("ECON 101", first_meeting="M", begins=slot, component=role)["candidates"]
    assert exam_for("BIOLOGY 172")["basis"] == "need_section"
    assert exam_for("BIOLOGY 172", section="005")["basis"] == "special_schedule"
    assert exam_for("BIOPHYS 150")["basis"] == "confirm_subject_alias"
    result = exam_for("EECS 280")
    assert len(result["candidates"]) == len(result["requires_conflict_permission"]) == 1


def test_priority_is_graded_only_with_sufficient_evidence():
    assert waitlist_policy("ECON 101")["verify_all_lectures_full"]
    assert waitlist_policy("ECON 451", elective=True)["order"] == "fifo_if_open"
    assert waitlist_policy("ECON 453")["order"] == "confirm_elective_classification"
    base = dict(elective=True, graduating=True, declared="minor", registered_elective_credits=2, before_juniors=True)
    for patch, expected in [({}, True), (dict(before_juniors=False), False), (dict(graduating=None), None),
                            (dict(declared="neither"), False), (dict(registered_elective_credits=3), False),
                            (dict(declared="major", registered_elective_credits=8), True),
                            (dict(declared="major", registered_elective_credits=9), False)]:
        result = waitlist_policy("ECON 499", **dict(base, **patch))
        assert result["urgent_priority"] is expected and result["waitlist_open"] is None
    with pytest.raises(ValueError):
        waitlist_policy("ECON 450", before_juniors=1)


# Artificial headers and times only. Not samples of a downloaded FA2026.csv.
CSV = """SUBJECT,CAT #,CLASS #,SEC,CMP,DAYS,CLASS TIME,STAFF,CR,FLAG
ECON,101,19162,500,LEC,MoWe,1:00PM-2:30PM,DROP_THIS,4,R
ECON,101,19162,500,LEC,Fr,13:30-14:00,DROP_THIS,4,R
ECON,453,99999,002,SEM,TBA,TBA,DROP_THIS,3,
MATH,999,99998,003,SEM,TBA,TBA,DROP_THIS,4,
"""


def test_anonymous_local_adapter_skips_unknown_fields_and_never_infers_capacity():
    result = extract(StringIO(CSV), retrieved="2026-12-20", headers={"credits": "CR", "reserve_code": "FLAG"})
    assert result["source_rows"] == 3 and result["class_count"] == 2
    assert result["csp_identity_matches"] == ["19162"]
    assert "DROP_THIS" not in json.dumps(result) and "99998" not in json.dumps(result)
    one, two, three = result["records"]
    assert one["days"] == "MW" and one["start"] == "13:00" and two["days"] == "F" and three["days"] is None
    assert one["credits"] == "4" and one["reserve_code"] == "R" and one["section_max"] is None
    for malformed in ["1:00-2:30PM", "25:00-26:00", "TBA", "12:00PM-10:30AM"]:
        with pytest.raises(ValueError):
            extract(StringIO(CSV.replace("1:00PM-2:30PM", malformed)), retrieved="2026-12-20")
    for headers in ({"instructor": "STAFF"}, {"room": "SEC"}, {"start": "TIME"}):
        with pytest.raises(ValueError):
            extract(StringIO(CSV), retrieved="2026-12-20", headers=headers)
