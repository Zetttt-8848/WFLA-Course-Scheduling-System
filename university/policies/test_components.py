import json
from pathlib import Path

import pytest

from .component_sources import hour
from .components import (PR, ST, ND, candidates, links, meetings, metadata, progress_rows,
                         review_math51, review_princeton, summarize)


def test_source_matching_no_live_or_derived_denominators():
    for school, counts in [(PR, (45, 45, 36)), (ST, (75, 72, 90)), (ND, (26, 26, 144))]:
        info = summarize(school)
        assert (info["rows"], info["timed"], info["candidate_pairs"]) == counts
        for r in meetings(school):
            assert r["retrieved"] == "2026-12-20" and r["source"].startswith("https://")
            assert all(r[x] is None for x in ["section_max", "seat_available", "eligibility_verified",
                                             "first", "last"])
            assert r["status"] != "Canceled"
        assert all(x["section_authorized"] is None for x in candidates(school))
    for item in progress_rows():
        assert item["evidence_type"] == "real_partial" and Path(item["artifact_path"]).is_file()
    assert not any(s in json.dumps(metadata()) for s in ("@", '"instructor"', "enrolled"))


def test_princeton_preserves_cancellations_and_irregular_seat_fields():
    full = list(meetings(PR, include_canceled=True))
    assert len({r["number"] for r in full if r["number"]}) == 40
    assert len([r for r in full if r["status"] == "Canceled"]) == 9
    rows = {r["number"]: r for r in meetings(PR) if r["number"]}
    assert rows["21188"]["room_capacity"] == 246
    assert rows["21188"]["open_reported"] == 81
    assert rows["21190"]["room_capacity"] == 32
    assert rows["21190"]["start"] == "10:40" and rows["21190"]["end"] == "12:00"
    assert rows["22499"]["status"] == "Closed" and rows["22499"]["open_reported"] == -10
    assert len([r for r in rows.values() if r["open_error"] and r["open_reported"] is None]) == 8
    assert sum(r["additional_source"] is not None for r in rows.values()) == 7
    assert len([x for x in candidates(PR) if x["lecture"]["course"] == "COS 226"]) == 6
    assert "22471" not in rows


def test_aliases_are_a_single_admission_pool_reference():
    eco = review_princeton("ECO 328", standing="first_year", qualifications=["calculus"])
    assert eco["course"] == "ENV 304" and len(eco["reservations"]) == 3
    assert sorted(eco["flags"]) == ["outside_standing", "verify_reservation_pool"]
    assert review_princeton("SML 305")["course"] == "COS 302"
    assert review_princeton("COS 217", standing="graduate", qualifications=["ECE 115"])["flags"] == [
        "graduate_application_exception"]
    assert review_princeton("COS 429", qualifications=[
        "COS 217", "COS 226", "simultaneous_COS_324"])["unsatisfied"] == []
    assert review_princeton("COS 424", qualifications=["ORF 245"])["unsatisfied"] == [
        ["COS 324", "ECE 435", "ml_equivalent"]]
    with pytest.raises(KeyError):
        review_princeton("ECO 999")


def test_stanford_ace_does_not_replace_discussion():
    rows = [r for r in meetings(ST) if r["course"] == "MATH 51"]
    assert len(rows) == 23 and len([r for r in rows if r["additional_source"]]) == 5
    assert all(x["secondary"]["component"] == "discussion" for x in candidates(ST))
    assert list(links(ST))[1]["details"]["minimum_math51_grade_for_s"] == "C-"
    assert review_math51(first_math=True, math21_credit=False, diagnostic=True)["checks"] == [
        "missing_math21_credit"]
    assert review_math51(first_math=True, math21_credit=True, diagnostic=False)["checks"] == [
        "missing_diagnostic"]
    with pytest.raises(ValueError):
        review_math51(first_math=1)


def test_nd_code_distinguishes_two_section_01s_and_keeps_exams_separate():
    assert list(links(ND))[0]["relation"] == "reciprocal_corequisite"
    assert sorted(r["course"] for r in meetings(ND) if r["section"] == "01") == [
        "MATH 10350", "MATH 12350"]
    assert len(metadata()[1]["nd"]["exams"]) == 4
    assert all(x["days"] in {"MWF", "R"} for x in meetings(ND))
    assert (hour("12pm"), hour("1:20"), hour("8:20")) == ("12:00", "13:20", "08:20")
    with pytest.raises(ValueError):
        hour("24:00")
