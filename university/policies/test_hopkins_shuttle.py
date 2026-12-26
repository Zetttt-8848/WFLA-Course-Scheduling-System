import pytest

from . import hopkins_shuttle as h


def test_timepoint_examples_and_uncertainty():
    def check(t, dest):
        return h.handoff("2026-09-08",t,dest,to_stop=5,from_stop=5)
    assert check("07:31","08:00")["departure"] == "07:36"
    assert check("09:26","10:15")["departure"] == "09:40"
    assert check("09:50","10:15")["slack_minutes"] == [-10,0]
    assert check("09:50","10:15")["verified_feasibility"] is None
    assert check("10:05","10:12")["status"] == "below_typical"
    assert check("11:15","12:45")["status"] == "outside_subset"
    assert check("11:55","12:25")["status"] == "covers_typical"
    assert check("15:56","16:40")["departure"] == "16:07"
    assert check("16:03","16:40")["departure"] == "16:15"
    assert check("16:11","16:40")["departure"] == "16:22"
    assert check("17:48","18:22")["departure"] == "18:00"
    assert check("17:56","18:22")["status"] == "outside_subset"
    assert h.handoff("2026-11-26","12:00","12:50",to_stop=5,from_stop=5)["status"] == "no_service"
    assert h.handoff("2026-10-18","12:00","12:50",to_stop=5,from_stop=5)["status"] == "outside_subset"
    for args in [("11:30","11:29",0),("24:00","11:25",0),("11:00","12:00",True),("11:00","12:00",-1)]:
        with pytest.raises(ValueError):
            h.handoff("2026-09-08",args[0],args[1],to_stop=args[2],from_stop=0)


def test_intersection_and_direction():
    base = dict(school_id="jhu.edu",term="2026-fall")
    first = dict(base,location="Homewood Campus",intervals=[
        dict(end="09:50",calendar_dates=["2026-09-08","2026-09-15"]),dict(calendar_dates=None)])
    second = dict(base,location="Peabody",intervals=[dict(start="10:15",calendar_dates=["2026-09-15"])])
    evidence = list(h.review(first,second,to_stop=5,from_stop=5))
    assert len(evidence) == 2 and evidence[0]["date"] == "2026-09-15"
    assert evidence[1]["status"] == "unresolved_dates"
    with pytest.raises(ValueError):
        list(h.review(second,first,to_stop=5,from_stop=5))
    with pytest.raises(ValueError):
        list(h.review(dict(first,known_canceled=True),second,to_stop=5,from_stop=5))
