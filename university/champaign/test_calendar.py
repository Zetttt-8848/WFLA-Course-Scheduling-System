from copy import deepcopy
from itertools import product
from time import monotonic

import pytest

from .calendar import Calendar, minutes, pattern, project, band
from .audit import Independent, Rejected
from .move import Event, choices, fitting, optimize, schedule, value, events


def toy():
    cal = dict(first="2026-08-24",last="2026-09-11",overrides=[],windows=[],
               breaks=[dict(first="2026-09-07",last="2026-09-07")])
    places = [dict(room_id=f"{b.lower()} | {n}",building=b,room=n,kind=t,capacity=cap)
              for b,n,cap,t in [("A","1",20,"tables"),("A","2",30,"tables"),
                                ("B","3",30,"tables"),("C","4",29,"tables"),
                                ("C","5",32,"lab"),("C","6",90,"tables")]]
    def meeting(course, room, start, stop, first="2026-08-24", last="2026-09-11", cross=()):
        q = places[room]
        return dict(room_id=q["room_id"],building=q["building"],room=q["room"],
                    course=course,ref=course.replace(" ",""),days="M",first=first,last=last,
                    index=1,start=start,end=stop,clock_status="fixed",cross_list=list(cross))
    rows = [meeting("X 100",0,"09:00","10:00",cross=["A 500"]),
            meeting("A 500",0,"09:00","10:00"),
            meeting("A 401",0,"09:45","10:15"),
            meeting("Q 402",0,"10:10","10:20"),
            meeting("X 201",1,"09:30","10:30"),
            meeting("X 301",2,"10:30","11:30"),
            meeting("X 101",3,"09:30","10:15",first="2026-09-07"),
            meeting("A 600",5,"17:00","18:00",first=None,last=None)]
    return places,rows,{"calendar":cal}


def test_full_claim_partition_and_no_double_count():
    c = Calendar(toy())
    checker = Independent(toy())
    checker.check_calendar(c.inventory)
    assert len(c.bundles)==3 and len(c.overlap)==4
    assert c.inventory["reasons"]=={"projected":6,"no_teaching_dates":1,"room_missing_dates":1}
    assert minutes(c.ug["a | 1"])==120
    assert minutes(c.fixed["a | 1"])==160
    assert minutes(c.crowded["a | 1"])==130
    assert sum(v["posted_min"] for v in c.inventory["dates"] if v["date"]=="2026-09-07")==0
    assert {k:set(v) for k,v in fitting(c).items()}==checker.opportunities
    assert [band("X "+n) for n in ["050","399","400","500","1X"]] == [
        "prep","ug","mixed","other","unknown"]
    for name in ["dates","rooms","levels"]:
        x = deepcopy(c.inventory)
        x[name].pop()
        with pytest.raises((Rejected,ValueError)):
            checker.check_calendar(x)


def test_tiny_joint_matches_all_assignments_and_collisions():
    c = Calendar(toy())
    review = Independent(toy())
    allowed = fitting(c)
    assert [e.name for e in events(c)]==list(review.closures())
    for event, policy in product(events(c),("none","building","campus")):
        opts = choices(c,allowed,event,policy)
        best = None
        keys = sorted(opts)
        for targets in product(*[(None,*opts[k]) for k in keys]):
            assignment = {k:v for k,v in zip(keys,targets) if v is not None}
            score = value(c,assignment)
            try:
                review.review(event.name,policy,dict(mapping=assignment,mode=policy,objectives=score))
            except Rejected as exc:
                assert "collision" in str(exc)
                continue
            best = max(best or (0,0,0,0),(score[0],score[1],-score[2],-score[3]))
        answer = schedule(c,allowed,event,policy)
        review.review(event.name,policy,answer)
        a,b,d,e = answer["objectives"]
        assert best==(a,b,-d,-e)
        if event.name=="building/A" and policy=="campus":
            assert len(answer["mapping"])==2 and answer["conflicts"]==1
            assert sorted(answer["mapping"].values())==["b | 3","c | 4"]


def test_tampered_closed_insufficient_unspecified_or_double_use():
    c = Calendar(toy())
    checker = Independent(toy())
    event = Event("building","A",("a | 1","a | 2"))
    opts = choices(c,fitting(c),event,"campus")
    plan = schedule(c,fitting(c),event,"campus")
    k, = c.by_room["a | 2"]
    for room in ("a | 1","a | 2","c | 4","c | 5","c | 6","Z"):
        with pytest.raises(Rejected):
            checker.review(event.name,"campus",dict(plan,mapping={k:room}))
    with pytest.raises(Rejected, match="collision"):
        checker.review(event.name,"campus",dict(plan,mapping={j:"b | 3" for j in opts}))
    with pytest.raises(Rejected, match="objective"):
        checker.review(event.name,"campus",dict(plan,objectives=[1001]*4))
    with pytest.raises(Rejected, match="Mislabeled"):
        checker.review(event.name,"none",plan)
    with pytest.raises(Rejected, match="locked"):
        checker.review(event.name,"campus",dict(plan,mapping={"arbitrary":"b | 3"}))
    chosen,status,_,_ = optimize(c,opts,monotonic()-1)
    assert status=="BUDGET"
    checker.review(event.name,"campus",dict(plan,mapping=chosen,objectives=value(c,chosen)))


def test_incomplete_and_nonstandard_intervals_not_treated_as_empty():
    data = toy()
    r = data[1][0]
    r["clock_status"] = "arranged"
    c = Calendar(data)
    assert "a | 1" in c.pending
    assert all("a | 1" not in qs for qs in fitting(c).values())
    with pytest.raises(ValueError):
        pattern(629,640)
    with pytest.raises(ValueError):
        pattern(630,630)
    first = data[1][1]
    assert minutes(project(data[2],dict(first,first="2026-08-01",last="2026-08-27")))==60
    assert project(data[2],dict(first,first="2026-08-01",last="2026-08-20"))==0
