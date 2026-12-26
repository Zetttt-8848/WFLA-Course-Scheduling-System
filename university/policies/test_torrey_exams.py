import os

import pytest

from . import torrey_exams as x


def test_general_matrix_is_not_a_term_schedule():
    assert x.template("MW","17:00") is None
    assert x.template("TR","11:15") is None
    assert x.template("MWF","08:30")["dates"] == ["2026-12-07"]
    assert x.template("TR","09:30")["dates"] == ["2026-12-10"]
    assert x.template("TR","10:00")["dates"] == ["2026-12-05","2026-12-12"]
    assert x.template("MWF","20:30")["start"] == "19:00"
    assert x.template("TR","20:30")["dates"] == ["2026-12-08"]
    samples = list(x.examples())
    assert len(samples) == 11
    assert {r["id"] for r in samples if r["comparison"]=="date_differs"} == {
        "00001806","00001807","00001808"}
    assert {r["course"] for r in samples if r["comparison"]=="no_exact_weekday_template"} == {"CSE-152A"}
    assert next(x.progress_rows())["coverage"] == x.summary()


def test_same_time_half_open_boundaries_and_distinct_dates():
    def exam(sid, subject, start, end):
        return dict(parent_id=sid,course=subject,date="2026-10-22",start=start,end=end,source="demo")
    a = exam("a","A","20:00","20:50")
    b = exam("b","B","20:50","21:10")
    c = exam("c","C","20:10","20:40")
    d = dict(c,parent_id="d",date="2026-11-19")
    assert list(x._edges([a,b,d],[])) == []
    clash, = x._edges([a,b,c,d],[])
    assert (clash["left_id"],clash["right_id"]) == ("a","c")
    assert clash["confirmed_clash"] is None
    assert list(x._edges([a,dict(c,course="A")],[])) == []
    with pytest.raises(ValueError):
        list(x._apply_mode([], "optimistic"))


def test_midterm_revision_not_an_additional_event():
    mi = dict(course="MATH 142A",parent_id="00001806",date="2026-10-22",
              start="20:00",end="21:20",source="demo")
    ttc = dict(mi,course="MATH 010A",parent_id="00001496",date="2026-10-23",start="18:00",end="18:50")
    assert len(list(x._apply_mode([mi,ttc],"department"))) == 2
    unchanged, = x._apply_mode([mi,ttc],"ttc_pending")
    changed, = x._apply_mode([mi,ttc],"course_windows")
    assert unchanged["end"] == changed["department_end"] == mi["end"] == "21:20"
    assert changed["end"] == "21:00"


@pytest.mark.skipif(not os.getenv("WFLA_UCSD_MATH_CSV"), reason="Optional approved P50 projection")
def test_two_course_counts_and_final_screens():
    report = x.audit(os.environ["WFLA_UCSD_MATH_CSV"])
    assert report["screened_components"] == 401 and report["prefix_options"] == 324
    assert report["final_review_lecture_keys"] == 78
    assert report["final_review"] == dict(template_only=60,ttc_no_common_appointment=7,
                                         date_only_agrees=2,clock_agrees=5,date_differs=3,no_exact_weekday_template=1)
    modes = report["modes"]
    assert modes["ttc_pending"] == modes["course_windows"]
    for mode,counts in (("department",(50,396,28,228,1075,844,40374)),
                        ("course_windows",(42,292,12,160,797,96,41400))):
        report = modes[mode]
        windows,component,mutual,unique,a,b,remaining = counts
        assert report["mi_parent_windows"] == windows
        assert report["edges_by_date_and_id"] == {"mi_component":component,"mi_mi":mutual}
        assert report["unique_id_pairs"] == unique
        assert report["pair_counts"] == dict(different_course_pairs=49828,regular_overlaps=7535,
                                             no_detected_intersection=remaining)
        assert report["new_flags_by_overlap"] == {"mi_component":a,"mi_mi":b}
        assert report["new_flags"] + remaining + 7535 == 49828
        assert report["actual_conflicts"] is None
