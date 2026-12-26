import pytest
from . import boston_spaces as b


def test_four_indexed_rooms_and_37_direct():
    rooms = {r["room_key"]:r for r in b.rooms()}
    assert len(rooms) == 42
    assert {key:r["capacity"] for key,r in rooms.items() if r["method"] == "indexed_directory"} == {
        "CGS 129":605, "MCS B33":35,"STO B50":220,"PSY B53":44}
    assert rooms["CDS 701"]["capacity"] is None and rooms["CDS 701"]["status"] == 404
    assert rooms["CDS 364"]["tag"] == "Proprietary (Charles River Campus)"
    assert rooms["CAS 426"]["capacity"] == 48
    assert all(r["verified_availability"] is r["permission_verified"] is None for r in rooms.values())
    assert b.summarize()["matched_method"] == {"directory":37,"indexed_directory":4}


def test_codes_are_not_section_limits():
    slots = list(b.meetings())
    assert len(slots) == 86
    lab = [r for r in slots if r["room"] == "CDS 364"]
    assert len(lab) == 28 and len({r["course"] for r in lab}) == 5
    assert all(r["nominal_room_limit"] == 35 for r in lab)
    assert all(r["section_max"] is r["seat_available"] is r["verified_room"] is None for r in slots)
    assert not list(b.overlaps())
    assert b.summarize()["status"] == {"directory_match":82, "unverified_code":3, "conflicting_note":1}
    check, = [r for r in slots if r.get("room_alert")]
    assert (check["course"],check["section"],check["directory"]["capacity"]) == ("CAS CS 506","A9",42)
    assert check["nominal_room_limit"] is None


def test_screen_is_not_an_assignment():
    rows = list(b.screen("CAS CS 111","B7",places=35,features=("HDMI","Computer-Windows","Zoom Capable")))
    assert sum(r["passes_screen"] for r in rows) == 22
    assert {r["room"] for r in rows if r["overlaps"]} == {"CAS 213","CAS 522"}
    assert all(r["assignment_authorized"] is None and r["room"] != "CDS 364" for r in rows)
    assert not any(r["passes_screen"] for r in rows if r["features_unknown"] or r["overlaps"])
    with pytest.raises(ValueError):
        list(b.screen("CAS CS 111","B7",places=True))
    with pytest.raises(ValueError):
        list(b.screen("CAS CS 506","A9",places=35))
    with pytest.raises(ValueError):
        list(b.screen("CAS CS 111","B7",places=35,features={"not-a-label"}))
