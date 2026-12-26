"""Separate missing evidence, deterministic interpretations and experiment choices."""
import pytest

from ..madison.instance import resource_book, structure
from ..madison.registration import inputs
from . import madison_fig as m


def test_all_blocked_keys_trace_exact_meeting():
    groups, facilities, profile = inputs()
    originals, _, _, _ = structure(groups)
    rows = m.audit()
    blocked = resource_book(originals, facilities, profile)[-1]
    assert len(rows) == 27
    assert {r["id"] for r in rows} == set(blocked)
    assert sum(r["specialized_room_unverified"] for r in rows) == 16
    assert sum(len(r["links"]) for r in rows) == 31
    by_group = {g["fig"]: g for g in groups}
    for r in rows:
        assert r["room"] is None and r["teacher"] is None and r["asynchronous"] is None
        for link in r["links"]:
            s = by_group[link["fig"]]["slots"][link["slot_index"]]
            assert s["course"] == r["course"]
            assert s["class_number"] == link["class_number"]
            assert s["required"] == link["required"]
            assert link["raw"] == s["meetings"].split(" + ")[link["meeting_index"]]
            assert s["alternatives"][link["alternative_index"]]["components"][
                link["meeting_index"]] == r["original"]
    assert m.updated_groups() == groups
    assert m.recoveries() == {}
    assert m.summary()["additional_direct_observations"] == 0


def test_exact_choices_and_coattendance_witnesses():
    assert m.alternatives("LEC 1: 12:00 pm–12:50 TR") == [(720, 770)]
    assert m.alternatives("LEC 1: 12:00 am–12:50 TR") == [(0, 50), (0, 770)]
    assert m.alternatives("Lab 1: 11:00 am–1:30 MW") == [(660, 810)]
    assert m.alternatives("Lab 1: 11:00 pm–1:30 MW") == []
    with pytest.raises(ValueError):
        m.alternatives("LEC: Online")
    with pytest.raises(ValueError):
        m.recoveries("impute")
    rows = {r["id"]: r for r in m.audit()}
    assert rows["F223"]["choices"] == rows["F231"]["choices"] == []
    assert len(rows["F223"]["links"]) == 4
    assert len(rows["F111"]["links"]) == 2
    assert len(rows["F142"]["choices"]) == 3
    assert rows["F111"]["choices"][1]["end"] == 1260
    assert {(c["id"], c["fig"]) for c in rows["F111"]["choices"][1]["mandatory_overlaps"]} == {
        ("F110", "28"), ("F112", "28"), ("F122", "67")}
    assert not rows["F211"]["links"][0]["required"]


def test_layers_rebuild_without_granting_labs_or_online():
    evidence = {"F091": (720, 770), "F093": (540, 645), "F174": (505, 580),
                "F199": (480, 555), "F210": (660, 810), "F217": (480, 555)}
    atomic = {**evidence, "F111": (465, 540)}
    bounded = {**atomic, "F142": (1020, 1200), "F211": (1020, 1095), "F213": (1060, 1240),
               "F232": (1020, 1070), "F234": (1020, 1070), "F237": (465, 540)}
    initial, facilities, profile = inputs()
    frozen = structure(initial)
    for name, expected, known, remaining, gaps in zip(
        m.LAYERS, ({}, evidence, atomic, bounded), (52, 58, 59, 61), (27, 23, 22, 18), (22, 20, 19, 19),
        strict=True
    ):
        updates = m.recoveries(name)
        assert {sid: (x["start"], x["end"]) for sid, x in updates.items()} == expected
        groups = m.updated_groups(name)
        assert sum(g["complete_required_clock"] for g in groups) == known
        assert not any(g["overlaps_in_known_clocks"] for g in groups)
        assert not any(g["seat_limit"] is not None or g["headcount"] is not None for g in groups)
        revised = structure(groups)
        assert revised[1:] == frozen[1:]
        for old, new in zip(frozen[0], revised[0], strict=True):
            assert new == {**old, "original": updates.get(old["id"], old["original"])}
        blocked = resource_book(revised[0], facilities, profile)[-1]
        assert len(blocked) == remaining
        assert all(r["id"] in blocked for r in revised[0] if r["kind"] == "LAB")
        assert {"F223", "F231"} <= set(blocked)
        assert m.summary()["layers"][name]["groups_with_required_gaps"] == gaps
    assert m.updated_groups() == initial
