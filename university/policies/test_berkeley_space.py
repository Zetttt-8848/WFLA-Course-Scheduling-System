"""Room ceiling, section limit, equipment count and delivery identity are distinct."""
from collections import Counter
from . import berkeley_space as s


def test_dual_capacity_evidence_and_uncertainty():
    rooms = {row["room"]: row for row in s.rooms()}
    assert len(rooms) == 141
    assert all(row["at_time_available"] is None for row in rooms.values())
    assert rooms["Wheeler 120"]["nominal_ceiling"] is None
    assert rooms["Wheeler 120"]["supplement"]["seats"] == rooms["Wheeler 120"]["prior"]["maximum"] == 40
    assert rooms["Wheeler 204"]["prior"]["standard"] == 56
    assert rooms["Stanley 177"]["nominal_ceiling"] == 45
    assert rooms["Cory 521"]["nominal_ceiling"] == 52
    assert rooms["Cory 540AB"]["nominal_ceiling"] == 55
    assert rooms["Cory 293"]["nominal_ceiling"] == 30
    assert rooms["Cory 105"]["supplement"]["budget_work_areas"] == 0
    for row in rooms.values():
        if row["supplement"].get("kind") == "esg_lab":
            assert row["nominal_ceiling"] is None
    room = rooms["The Gateway Building B1012"]
    assert room["nominal_ceiling"] is None and room["supplement"]["occupants_only_for_booking"]
    assert rooms["The Gateway Building 1210"]["supplement"]["occupants_only_for_booking"] is None


def test_row_keys_and_exclusions():
    rows = list(s.meetings())
    assert len(rows) == len({(r["ccn"], r["occurrence"]) for r in rows}) == 783
    assert len({r["ccn"] for r in rows}) == 775
    assert len({r["ccn"] for r in rows if r["search"]}) == 369
    assert all(r["authorized_teacher"] is None and r["actual_capacity"] is None for r in rows)
    assert all(not r["room"] and not r["start"] for r in rows if r["state"] != "timed")
    assert [r["occurrence"] for r in rows if r["ccn"] == "34232"] == [1, 2]
    assert [r["ccn"] for r in rows if r["search"] and r["search"]["differences"]] == ["29603"]
    assert Counter(r["support_basis"] for r in rows if r["support_basis"]) == {
        "same_label_or_ee_subject": 35, "abbreviated_or_variant_label_review": 39}
    assert sum(r["nominal_ceiling"] is not None for r in rows) == 472
    assert sum(r["nominal_ceiling"] is not None and r["search"] is not None for r in rows) == 270
    wheeler, = [r for r in rows if r["ccn"] == "29147"]
    assert wheeler["nominal_ceiling"] == 744 and wheeler["search"]["limit"] == 1750


def test_review_all_concurrencies_without_dropping_lab_sessions():
    pairs = list(s.concurrent())
    assert len(pairs) == 152
    assert all(p["same_pattern"] and p["joint_instruction"] is None and
               p["confirmed_conflict"] is None for p in pairs)
    def between(left, right):
        return [p for p in pairs if {p["left"]["ccn"], p["right"]["ccn"]} == {left, right}]
    assert len(between("34232", "34235")) == 2
    assert between("29766", "29197")[0]["room"] == "Cory 125"
    assert len(between("29880", "29888")) == len(between("29650", "29880")) == 1
