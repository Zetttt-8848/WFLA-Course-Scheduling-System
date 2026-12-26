import pytest

from . import hopkins_cs as h


def test_explicit_panel_differences_and_atomic_sections():
    rows = {(r["course"],r["section"]):r for r in h.facts()}
    assert len(rows) == 21
    assert sum(len(r["intervals"]) for r in rows.values()) == 27
    assert {key for key,r in rows.items() if r["struck"]} == {("EN.601.104","04")}
    assert {key:(r["department_limit"],r["search_limit"]) for key,r in rows.items() if r["discrepancy"]} == {
        ("EN.601.226","01"):(39,43),("EN.601.226","02"):(29,32)}
    assert sum(r["matching_limit"] is not None for r in rows.values()) == 18
    assert rows["EN.601.104","01"]["last"] == "2026-10-26"
    slots = [r for r in rows.values() if r["course"]=="EN.601.230"]
    assert len(slots) == 6 and all(r["matching_limit"] == 15 and len(r["intervals"])==2 for r in slots)
    assert all(r["intervals"][0] == dict(days="TR",start="12:00",end="13:15") for r in slots)
    assert all(r["confirmed_cancellation"] is r["registration_verified"] is r["seat_available"] is None
               for r in rows.values())


def test_anonymous_review_is_not_authorization():
    def warnings(num, section="01",**params):
        result = h.review("EN.601."+num,section,**params)
        assert result["eligible"] is result["seat_available"] is None
        return result["flags"]
    assert "outside_audience" in warnings("104",initial_restrictions=False,affiliations={"CS_minor"})
    assert "struck_in_department" in warnings("104","04")
    assert "not_incoming_first_year" in warnings("220","02",incoming_first_year=False)
    assert "missing_prerequisite_evidence" in warnings("226",qualifications={"EN.601.220"})
    info = warnings("226",qualifications={"EN.601.220>=C+"},grades_posted=True,
                    affiliations={"Robotics_minor"},initial_restrictions=True)
    assert info == ["conflicting_denominators"]
    assert warnings("230","04",qualifications={"EN.601.220>=C+"},credits_claimed=["EN.601.231"],
                    affiliations={"CS_minor"},initial_restrictions=True) == ["exclusive_credit"]
    assert warnings("164","02") == []
    with pytest.raises(ValueError):
        warnings("220",affiliations="CS_major")
    with pytest.raises(ValueError):
        h.compare([])
