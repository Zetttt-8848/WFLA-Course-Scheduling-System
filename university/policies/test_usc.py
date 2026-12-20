from collections import Counter

import pytest

from . import usc


def test_primary_index_and_pilot_edition():
    rows = list(usc.inventory())
    assert (len(rows), len(set(p["program"] for p in rows))) == (244, 243)
    assert {p["school"] for p in rows if p["program"] == "ANAT"} == {"MEDK", "DNTR"}
    assert len([p for p in rows if p["school"] == "ENGV" and p["sampled"]]) == 16
    facts = next(usc.progress_rows())["coverage"]
    assert (facts["sampled_programs"], facts["panels_with_sections"]) == (19, 727)
    assert (facts["listed_sections"], facts["unique_section_ids"], facts["repeated_ids"]) == (1558, 1436, 120)
    assert facts["inconsistent_ids"] == 0 and facts["explicit_alias_panels"] == 60
    assert (facts["timed_listings"], facts["timed_ids"], facts["timeslots"]) == (1350, 1236, 1355)
    assert facts["d_clearance_icons"] == 768 and facts["room_displays"] == {"sign_in": 1558}
    assert facts["verified_bundle_capacity"] is None and facts["verified_enrollment"] is None
    with pytest.raises(ValueError):
        list(usc.inventory("../"))


def test_clock_split_midday_unknown_and_alias_integrity():
    assert usc.intervals("Tue, Thu, 11:00 am-12:20 pm") == [dict(days="TR", start="11:00", end="12:20")]
    assert usc.intervals("Mon, Wed, TBA") == [dict(days="MW", start=None, end=None)]
    assert usc.intervals("Tue, 9:00-10:30 am + unknown") == [dict(days=None, start=None, end=None)]
    data = list(usc.meetings())
    split = [r for r in data if r["section"] == "30406"]
    assert Counter(x["course"] for x in split) == {"BME 608": 2, "EE 608": 2}
    assert [r["days"] for r in split] == ["M", "F", "M", "F"]
    assert all(r["intervals_in_section"] == 2 and r["listings_for_id"] == 2 for r in split)
    assert all(r["room"] is None and r["first"] is None and r["session"] is None and
               r["seat_available"] is None and r["undergraduate_verified"] is None for r in data)
    section = next(s for s in usc.identities() if s["section"] == "30401")
    assert section["courses"] == ["CSCI 611", "EE 546", "ISE 546"]
    assert section["common_seat_pool"] is None


def test_required_component_ceiling_is_not_live_supply():
    grouped = {r["course"]: r for r in usc.courses()}
    a, b, c = [grouped["CSCI " + k] for k in ("102", "103", "104")]
    assert a["basis"] == "multiple_lectures_unverified_links" and a["nominal_component_ceiling"] == 190
    assert b["basis"] == "one_lecture_candidate" and b["nominal_component_ceiling"] == 220
    assert {key: value["published_sum"] for key, value in b["component_pools"].items()} == {
        "Lecture": 220, "Lab": 221, "Quiz": 220}
    assert c["component_pools"]["Lab"]["published_sum"] == c["nominal_component_ceiling"] == 192
    assert b["available_capacity"] is None and a["verified_pairs"] is None
    assert not grouped["CSCI 270"]["all_fixed"]
    assert grouped["CSCI 380"]["nominal_component_ceiling"] is None


def test_ids_and_program_aggregate_suppression():
    stats = list(usc.program_totals())
    assert len(stats) == 18
    assert all(v["observations"] >= 10 and v["numerator"] >= 10 and not v["cross_program_sum_allowed"]
               for v in stats)
    c = next(v for v in stats if v["program"] == "CSCI")
    assert (c["observations"], c["numerator"], c["denominator"]) == (210, 13015, 18805)
    assert all(r["program"] != "EIS" for r in stats)
    assert all(not {"numerator", "registered", "name", "email", "instructor"}.intersection(r) for r in usc.sections())


def test_session_table_and_nominal_rooms_stay_separate():
    raw = {r["session"]: r for r in usc.sessions()}
    assert len(raw) == 99 and len({(r["first"], r["last"]) for r in raw.values()}) == 46
    assert raw["001"]["last"] == "2026-12-04" and raw["278"]["last"] == "2026-12-09"
    assert all(r["section_mapping"] is None for r in raw.values())
    rooms = {(r["building"], r["room"]): r for r in usc.rooms()}
    assert len(rooms) == 219 and len(list(usc.rooms("UPC"))) == 212
    assert rooms["SAL", "101"]["capacity"] == 263
    assert all(r["service"] is None and r["assignable"] is None for r in rooms.values())
