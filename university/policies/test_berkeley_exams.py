from . import berkeley_exams as ex, berkeley_staff as staff


def test_fixed_coverage():
    rows = list(ex.fixed_exams())
    assert len(rows)==len({e["event_id"] for e in rows})==39
    assert len(list(ex.fixed_exams(include_previous=False)))==23
    assert sum(e["role"]=="final" for e in rows)==16
    assert all(e["grid_period"] in (1,2,3,4) for e in rows if e["role"]=="final")
    index = {row["key"]:row for row in staff.meetings() if row["component"]=="LEC"}
    for event in rows:
        assert [index[k]["course"] for k in event["keys"]]==event["courses"]
        assert event["source"].startswith("https://")
    assert sum(e["keys"]==["29078","29182"] for e in rows)==2


def test_exam_conflicts_and_alternates():
    pairs = list(ex.conflicts())
    assert len(pairs)==9
    hidden = [(p["date"],p["minutes"]) for p in pairs if not p["recurring_lecture_overlap"]]
    assert sorted(hidden)==[("2026-10-01",120),("2026-10-15",60),("2026-11-05",60)]
    assert all(p["observed_student_conflict"] is None for p in pairs)
    shared, = [p for p in pairs if p["left"]=="cs-61A-final"]
    assert shared["left_alternate_minutes"]==shared["right_alternate_minutes"]==0
    assert not ex._period("2026-12-16","11:00","14:00")
    raw = {r["event_id"]:r for r in ex.fixed_exams()}
    assert raw["cs-61C-final"]["alternative"]["start"]=="14:30"
    assert raw["cs-61C-final"]["alternative"]["end"] is None
    assert raw["cs-161-midterm"]["alternative"]["authorized"] is False
    assert raw["cs-61A-final"]["alternative"]["authorized"] is None


def test_appointments_and_previous_dedup():
    rows = list(ex.appointments())
    assert len(rows)==len({e["event_id"] for e in rows})==19
    assert sum(t["retake"] for t in rows)==6
    a = [e for e in rows if e["course"]=="COMPSCI 61A"]
    assert len(a)==4
    assert len({e["alternatives_group"] for e in a if e["retake"]})==1
    assert a[0]["slot_minutes"]==60 and a[0]["stated_minutes"] is None
    assert all(e["slots"] is None and e["exact_bookable_dates"] is None for e in rows)
    assert all(e["opens_clock"]=="08:00" for e in rows if e["course"]=="COMPSCI 61C")
    assert sum("2026-11-11" in e["nonteaching_dates_in_range"] for e in rows)==2
    assert len(list(ex.window_pairs()))==6
    assert len(list(ex.window_pairs(include_retakes=True)))==7


def test_shared_teaching_not_shared_quota():
    pair = ex.linked_teaching()
    assert pair["keys"]==["29112","34649"]
    assert pair["first"]=="2026-09-04" and pair["shared_exams"]
    assert not pair["final_required_for_pnp"] and pair["shared_registration_quota"] is None
    assert pair["lower_division_61a_credit_only"]=="29112"
    assert not next(ex.dated_notes())["programming_experience_formally_required"]
