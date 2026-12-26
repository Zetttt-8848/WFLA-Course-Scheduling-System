import pytest

from . import hopkins_rooms as h


def test_directory_and_technology():
    rooms = {r["room_id"]:r for r in h.rooms()}
    assert len(rooms) == h.summary()["room_codes"] == 89
    assert sum(r["capacity"] for r in rooms.values()) == 4929
    assert all(r["term"] is r["permission"] is r["available"] is r["workstations"] is None for r in rooms.values())
    assert rooms["Hodson 110"]["capacity"] == 460 and rooms["Remsen 1"]["capacity"] == 326
    assert rooms["Gilman 132"]["published_label"] == "Gilman 132 (Nolan Room)"
    assert [k for k,r in rooms.items() if r["instructor_pc_needs_review"]] == ["Greenhouse 113"]
    assert {key for key,r in rooms.items() if r["detail"]} == {"Hodson 110","Remsen 1","Gilman 132","Shaffer 001"}
    assert h.summary()["by_type"] == {"student_lab":2,"byod":14,"instructor_station":73}
    assert len(h.summary()["feature_counts"]) == 13


def test_notice_review_unknown_features_and_aliases():
    assert h.summary()["screened_codes"] == 88 and h.summary()["screened_places"] == 4897
    assert [r["room_id"] for r in h.screen(1,require={"student_pcs"})] == ["Krieger 108"]
    lab, = list(h.screen(31,require={"student_pcs"},screened=False))
    assert lab["room_id"] == "Shaffer 001" and lab["renovation_notice"]
    assert "projector" not in lab["features"] and lab["detail"]["display"] == "flat_panel"
    assert not list(h.screen(13,building="Greenhouse",require={"lectern_pc"}))
    assert not list(h.screen(1,building="Jenkins"))
    assert h.canonical_building("Shriver Hall") == "Shriver"
    assert h.canonical_building("Remsen Hall") == "Remsen"
    with pytest.raises(ValueError):
        list(h.screen(1,require={"unknown"}))


def test_previous_building_observations():
    rows = list(h.math_references())
    assert len(rows) == 136 and sum(r["building"] is not None for r in rows) == 135
    assert {r["published_place"] for r in rows if r["room_candidates"] is None} == {"Jenkins"}
    assert all(r["room"] is r["actual_occupancy"] is None for r in rows)
    assert all("Shaffer 001" not in (r["room_candidates"] or []) for r in rows)
    assert next(h.progress_rows())["coverage"]["available_rooms"] is None
