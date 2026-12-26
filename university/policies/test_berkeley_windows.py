from datetime import date
import json

from . import berkeley_windows as w
import pytest


def test_lecture_rooms_and_links():
    rows = list(w.teaching())
    assert len(rows)==15 and len(list(w.attendance()))==5
    assert all(r["linked_registration"] is r["actual_seats"] is None for r in rows)
    optional, = (r for r in rows if r["component"]=="open_lab")
    assert optional["required_for_attendance"] is False and optional["parent_ccn"]=="27289"
    stat = [r for r in rows if r["course"].startswith("STAT ")]
    assert len(stat)==10 and sum(r["nominal_ceiling"] is not None for r in stat)==8
    assert {r["ccn"] for r in stat if r["indexed"]}=={"21139","21204","20727","20728"}
    assert all(r["indexed"]["section_max"]==35 for r in stat if r["indexed"])
    assert all(r["indexed"]["end"].endswith(":59") and r["end"].endswith(":00")
               for r in stat if r["indexed"])
    assert len([r for r in stat if r["required_for_attendance"]])==2
    assert sum(r["nominal_ceiling"] is None for r in stat if r["required_for_attendance"])==2


def test_assessments_and_conflicts():
    rows = list(w.fixed_exams())
    assert len(rows)==16 and sum(r["additional_slot"] for r in rows)==7
    before, = [r for r in rows if r["role"]=="midterm" and r["additional_slot"]]
    assert (before["date"],before["start"],before["end"])==("2026-10-15","20:00","22:00")
    flags, = w.lecture_conflicts()
    assert flags["weekly_overlap"] and flags["final_overlap"] and flags["final_date"]=="2026-12-15"
    assert flags["keys"] == (("MATH 51","27288"),("STAT 151A",None))
    quizzes = [r for r in w.discussion_quizzes() if r["course"]=="MATH 54"]
    assert len(quizzes)==10 and sum(date.fromisoformat(r["date"]).weekday()==4 for r in quizzes)==1
    assert all(r["additional_slot"] is False and r["start"] is None for r in quizzes)


def test_appointment_windows_and_limits():
    assert len(list(w.appointments()))==10
    joint, = w.shared()
    assert (joint["first"],joint["last"])==("2026-09-14","2026-09-17")
    a,b = joint["events"]
    assert a["ccn"]=="27289" and a["number"]==2 and a["stated_minutes"] is None
    assert b["course"]=="STAT 135" and b["number"]==1 and b["stated_minutes"]==50
    assert [r["nonteaching_dates_in_range"] for r in w.appointments() if r["nonteaching_dates_in_range"]] == [
        ["2026-09-07"], ["2026-11-11"]]
    assert w.pressure(36,36)["elapsed_minutes_at_least"] == 50
    assert w.pressure(36,37)["elapsed_minutes_at_least"] == 100
    for n in (-1, True, "3", 1.5):
        with pytest.raises(ValueError):
            w.pressure(n,4)
    report = next(w.progress_rows())["coverage"]
    assert report["reschedule_rule_confirmed"] is None
    assert json.loads(json.dumps(report))["intersecting_windows"]==1


def test_math_51_schedule_metadata_only(tmp_path):
    html = tmp_path/"demo.html"
    discussion = [f'{{ d:"{r["date"]}", w:"Quiz {r["number"]}", lec:"001", x:"In discussion section" }}'
                  for r in w.discussion_quizzes() if r["course"]=="MATH 51"]
    cbtf = [f'{{ d:"{r["first"]}", to:"{r["last"]}", w:"Quiz {r["number"]}", lec:"002", x:"At the CBTF" }}'
            for r in w.appointments() if r["course"]=="MATH 51"]
    html.write_text("<script>"+",".join(cbtf+discussion)+"</script>",encoding="utf8")
    assert w.check_math51(html)==dict(sha256_equal=False,projected_events_equal=True,matched_pattern_count=10)
    html.write_text("<script>"+",".join(cbtf+discussion[:-1])+"</script>",encoding="utf8")
    assert not w.check_math51(html)["projected_events_equal"]
