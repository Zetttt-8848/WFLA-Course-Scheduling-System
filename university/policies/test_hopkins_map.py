import pytest

from . import hopkins_map as h


def test_different_namespaces():
    buildings = list(h.buildings())
    assert len({b["map_no"] for b in buildings})==len(buildings)==24
    assert h.lookup("Gilman")["resolved"]==h.lookup("Gilman Hall")["resolved"]
    assert h.lookup("Gilman")["resolved"]["building_code"]=="0014"
    assert h.lookup("Gilman")["resolved"]["map_no"]==31
    assert not h.lookup("GI")["resolved"]
    assert not h.lookup("Gilman 132")["resolved"]
    assert not h.lookup("Jenkins")["resolved"]
    assert not h.lookup("Mergenthaler")["resolved"]
    assert {c["grid"] for c in h.lookup("Wyman Park")["candidates"]}=={"D2"}


def test_bloomberg_requires_room_keys():
    rooms = {r["room_id"]:r for r in h.room_references()}
    assert len(rooms)==89
    assert rooms["Bloomberg 276"]["map_reference"]["resolved"]["map_no"]==16
    assert h.FORUM in rooms["Bloomberg 276"]["sources"]
    assert h.CEREMONY in rooms["Bloomberg 272"]["sources"]
    assert {b["map_no"] for b in h.lookup("Bloomberg")["candidates"]}=={16,17}
    assert not h.lookup("Bloomberg")["resolved"]
    assert not rooms["Greenhouse 113"]["map_reference"]["resolved"]
    assert h.summary()["math_matches"]==dict(possible_wing=1,exact_name=6,hall_suffix=112,ambiguous_name=17)
    assert sum(r["map_reference"]["resolved"] is not None for r in rooms.values())==86


def test_capacity_changes_stay_separate():
    checks = {r["room_id"]:r for r in h.capacity_checks()}
    assert len(checks)==9
    assert checks["Bloomberg 275"]["kit_capacity"] is None
    assert checks["Bloomberg 272"]["older_capacity"] is None
    assert checks["Bloomberg 274"]["kit_capacity"]==48
    assert checks["Bloomberg 274"]["older_capacity"]==45
    assert sum(r["comparison"]=="different_values" for r in checks.values())==5
    assert not any(r["verified_term_capacity"] for r in checks.values())


def test_no_distance_extrapolation():
    pair = h.transfer("Gilman","Krieger",gap=0)
    assert pair["same_grid"] and not pair["same_entry"]
    assert pair["estimate"] is pair["verified_feasible"] is None
    assert h.transfer("Gilman","Gilman Hall")["same_entry"]
    assert h.transfer("Jenkins","Mergenthaler")["same_grid"] is None
    assert h.transfer("Mason Hall","Homewood Field",gap=10)["estimate"]["gap_minus_estimate"]==(-2,-2)
    assert h.transfer("Wolman Hall","Clark Hall",gap=7)["estimate"]["gap_minus_estimate"]==(-3,2)
    assert h.transfer("Clark Hall","Wolman Hall",gap=7)["estimate"] is None
    for gap in [True,-1,0.5,"10"]:
        with pytest.raises(ValueError):
            h.transfer("Clark Hall","Mason Hall",gap=gap)
