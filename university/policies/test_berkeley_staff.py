from collections import Counter
import json
import pytest

from . import berkeley_staff as r, berkeley_staff_source as src


def test_no_persistent_credit_strings():
    records = [
        ("00001",["Alpha Label","Beta Example"]),
        ("00002",["Alpha   Label","Beta Example"]),
        ("00003",["staff tbd"]),
        ("00004",["Test Item, Another Value"]),
        ("00005",[""]),
        ("00006",["Alpha Label","Incomplete"]),
    ]
    result = src.compare(records)
    assert result==src.compare(records[::-1])
    assert result["groups"]==[["00001","00002"],["00001","00002"]]
    assert result["unresolved"]==["00003","00004","00006"]
    assert set(result)=={"groups","blank","unresolved"}
    assert "Alpha" not in json.dumps(result)
    with pytest.raises(ValueError):
        src.compare(records+records)
    with pytest.raises(ValueError):
        src.groups_for({})


def test_staff_membership():
    rows = list(r.credits())
    assert Counter(t["status"] for t in rows)==dict(matched=331,blank=701,unresolved=10)
    assert len({x["ccn"] for x in rows})==1042
    data = r._sources()
    for key,page in data["pages"].items():
        manifest = src.timetable(key)
        assert len(manifest)==page["rows"]
        pool = "eecs" if key in ("CS","EE") else "math" if key=="math" else "econ"
        projected = {m["ccn"] for m in manifest if src.timed(key,m)}
        assert projected<={item["ccn"] for item in rows if item["pool"]==pool}
    assert not any(t["staff_keys"] for t in rows if t["status"]!="matched")


def test_clock_integrity_and_metadata():
    rows = list(r.meetings())
    keyed = {r._key(t):t for t in rows}
    assert len(keyed)==len(rows)==1060
    assert not any(t["section"] and t["section"].startswith("999") for t in rows)
    assert keyed["30272",1]["physical_room"] is None
    assert keyed["30272",2]["physical_room"]=="Physics Building 3"
    assert keyed["30272",1]["staff_keys"]==keyed["30272",2]["staff_keys"]
    assert keyed["29147",1]["units_display"]==4
    for t in rows:
        assert not t["units_display"] or t["units_source"].startswith("https://")
        assert t["approved_room_capacity"] is t["verified_staff_availability"] is None
    assert keyed["21139",1]["end"]=="12:00" and keyed["21139",1]["registration_end"]=="11:59"
    assert keyed["21902",1]["physical_room"] is None
    assert keyed["21900",1]["historical_limit"]==225 and keyed["21900",1]["nominal_ceiling"]==222
    assert sum(not t["ccn"] for t in rows)==6
    assert len(list(r.teams(rows)))==265
    assert sum(z["across_pools"] for z in r.rooms(rows))==85


def test_pair_joins_and_handover():
    rows = list(r.meetings())
    conflicts = list(r.overlaps(rows))
    assert len(conflicts)==161
    assert sum(t["room"] is not None for t in conflicts)==152
    assert sum(bool(t["staff_keys"]) for t in conflicts)==84
    assert sum(t["listing_evidence"]=="listed_together" for t in conflicts)==37
    assert all(t["confirmed_collision"] is None for t in conflicts)
    assert not any(t["cross_pool"] for t in conflicts)
    turns = list(r.turnovers(rows))
    assert len(turns)==397 and sum(t["cross_pool"] for t in turns)==59
    assert all(t["printed_gap_minutes"] in (0,1) for t in turns)
    assert any(t["from_room"]=="Evans 648" and t["to_room"]=="Wheeler 150" and t["staff_keys"] for t in turns)
    with pytest.raises(ValueError):
        list(r.turnovers(rows,max_gap_minutes=-1))
    with pytest.raises(ValueError):
        list(r.overlaps(rows+rows[:1]))


def test_daily_gap_uses_positive_intersection_only():
    sample = dict(course="X",occurrence=1,pool="mock",physical_room="Test 111",staff_keys=[])
    a = dict(sample,key="a",days="MWF",start="11:30",end="12:00")
    b = dict(sample,key="b",days="MW",start="12:00",end="13:00")
    assert not list(r.overlaps([a,b]))
    assert next(r.turnovers([a,b]))["days"]=="MW"
    assert not list(r.turnovers([a,dict(b,days="TR")]))
    assert next(r.overlaps([a,dict(b,start="11:59")]))["start"]=="11:59"
