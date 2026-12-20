import pytest
from .mit import courses,summary,decode
from .review import reviews
from ..catalogs.requirements.mit import read_subjects


def test_four_observation_frames_are_distinct():
    counts=reviews()
    assert counts["cornell.edu"]["meeting_patterns"]==counts["cornell.edu"]["dated"]==5413
    assert counts["illinois.edu"]["meeting_patterns"]==1673
    assert counts["columbia.edu"]["dated"]==counts["mit.edu"]["dated"]==0


def test_undergraduate_only_and_independent_unit_crosscheck():
    subjects={r["id"]:r for r in read_subjects()}
    courses_by_id={r["course"]:r for r in courses()}
    assert all(subjects[k]["level"]=="U" for k in courses_by_id)
    pairs=[(x["units"],subjects[k].get("unit_parts")) for k,x in courses_by_id.items() if x["units"]]
    assert len(pairs)==791 and all(x==y for x,y in pairs)
    assert not any(c["flags"].get("cancelled") and any(p["slots"] for p in c["sections"])
                   for c in courses_by_id.values())
    assert summary()["undergraduate_code_matches"]==981
    assert summary()["split_rows_reassembled"]==15
    assert summary()["other"]==2


@pytest.mark.parametrize("code,room",[("18.01","1-190"),("18.01A","2-190"),("18.01L","1-132"),
                                     ("18.02","26-100"),("18.022","35-225")])
def test_department_independent_clock_check(code,room):
    # Fall 2026 Mathematics course list, not the PDF from which courses() is built.
    c=next(r for r in courses() if r["course"]==code)
    e=next(t for t in c["sections"] if t["code"]=="LEC")
    assert [(x["days"],x["begin"],x["finish"],x["room"]) for x in e["slots"]]==[
        ("TR","13:00","14:00",room),("F","14:00","15:00",room)]
    assert e["slots"][0]["class_begin"]=="13:05"
    assert e["slots"][0]["class_finish"]=="13:55"


def test_continuations_partial_terms_and_room_exceptions():
    by={r["course"]:r for r in courses()}
    assert by["18.01A"]["flags"]["last"]=="2026-10-23"
    def sec(course,key):
        return next(t for t in by[course]["sections"] if t["code"]==key)
    assert sec("5.111","R06")["slots"][0]["begin"]=="11:00"
    assert [v["room"] for v in sec("8.01","L07")["slots"]]==["26-152","32-082"]
    assert sec("21M.460","L01")["slots"][-1]["finish"]=="20:30"
    assert decode("TR4,")==([],None)
    assert by["12.43"]["same_as"]==["16.83"]
    assert sec("12.43","LAB")["status"]=="review"
