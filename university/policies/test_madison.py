from collections import Counter

import pytest

from . import madison as m


def test_room_reconciliation():
    data = list(m.rooms())
    assert len(data) == len({r["room_id"] for r in data}) == 361
    buildings = list(m.buildings())
    assert {r["building"] for r in data} == {r["building"] for r in buildings}
    assert len({r["candidate_number"] for r in buildings}) == 38
    assert all(r["confirmed_sis_key"] is None for r in buildings)
    assert all(r["actual_occupancy"] is None and r["enrollment_limit"] is None
               and r["available_at_time"] is None and r["assigned_to_class"] is None for r in data)
    assert Counter(r["service"] for r in data) == {"In Service":356, "Offline":5}
    assert {r["room_id"]: (r["capacity"], r["additional_details"]["capacity"]) for r in data
            if r["capacity_disagreement"]} == {"grainger | 2080": (135,138), "morgridge | b2550": (78,80)}
    assert sum(r["capacity_disagreement"] is False for r in data) == 24
    assert len(list(m.screen(1))) == 354
    assert sum(bool(r["local_control_after"]) for r in data) == 4


def test_registered_attributes_and_secondary_equipment():
    key = {r["room_id"]:r for r in m.rooms()}
    assert key["grainger | 1295"]["service"] == "Offline"
    assert key["grainger | 1100"]["attributes"]["lecture_capture"] is True
    assert key["grainger | 1070"]["attributes"]["lecture_capture"] is False
    assert key["education | 151"]["attributes"]["lecture_capture"] is None
    assert key["engr hall | 1800"]["attributes"]["writing_surface"] is None
    assert key["van vleck | b130"]["attributes"]["writing_30ft"] is True
    assert key["morgridge | b2550"]["attributes"]["projection"] is True
    assert all(not r["attributes"]["tablet_arm"] or r["attributes"]["moveable_seating"] for r in key.values())
    assert {r["room"] for r in m.screen(20, features=["lecture_capture"])} == {"1100", "2120"}
    assert list(m.screen(80, features=["tablet_arm", "laptop_display", "writing_30ft", "room_darkening"])) == []
    with pytest.raises(ValueError):
        list(m.screen(10, features=["maps"]))
    with pytest.raises(ValueError):
        list(m.screen(20, features=["45"]))
    with pytest.raises(ValueError):
        list(m.screen(True))


def test_passing_context():
    meta = m.changeover()
    assert meta["ordinary_break_minutes"] == 15 and meta["paratransit_planning_minutes"] == 30
    assert meta["required_gap"] is None and meta["guaranteed_minutes"] is None
    examples = list(m.walk_examples())
    assert [s["minutes"] for s in examples] == [23, 20, 9, 10, 16]
    assert all(s["verified_2026"] is None and s["room_to_room_minutes"] is None for s in examples)
    assert next(m.progress_rows())["coverage"]["with_av_details"] == 26
