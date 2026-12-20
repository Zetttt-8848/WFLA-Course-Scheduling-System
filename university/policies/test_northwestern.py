import pytest

from .northwestern import check_business, meetings, pairs, sections, summarize
from .northwestern_extract import parse_schedule


def test_index_coverage_and_unknowns():
    stats = summarize()
    assert stats["subject_indexes"] == 134 and stats["indexes_with_listings"] == 133
    assert stats["states"] == {"timed": 2258, "tba": 1504, "unparsed": 46}
    assert stats["class_numbers"] == 3808 and stats["timed_entries"] == 2543
    assert stats["multiple_listings"] == 144 and stats["repeated_clocks"] == 69
    assert stats["dated_exam_rows"] == 18 and stats["chemistry_day_mismatch"] == 6
    assert stats["room_lookup"] == 19
    assert stats["catalog_index"] == stats["catalog_pages"] == 117
    assert stats["ug_match"] == 2346 and stats["ug_match_timed"] == 1378
    assert stats["links"] == {"necessary_pair": 8, "contradiction_review": 2}
    assert all(row["first"] is row["last"] is row["seat_available"] is None
               for row in sections())


def test_registration_conflicts_preserved():
    links = list(pairs())
    checked = [p for p in links if p["status"] == "necessary_pair"]
    assert all(p["department_agrees"] and p["bidirectional"] for p in checked)
    assert all(p["complete_clock"] is False and p["verified_enrollment"] is None for p in links)
    assert [(p["reference"], p["target"]) for p in checked[:3]] == [
        ("13060", "13093"), ("13061", "13094"), ("13062", "13095")]
    assert {p["target"] for p in links if p["status"] == "contradiction_review"} == {"12912", "13141"}
    assert all(p["lab_afternoon_choices"] for p in links)


def test_midterms_not_used_as_weekly_meetings():
    example = [m for m in meetings() if m["class_number"] == "13060"]
    assert [m["date"] for m in example] == [None, "2026-10-15", "2026-11-12"]
    assert example[0]["days"] == "MTW" and example[0]["department_days"] == "MTWF"
    assert example[0]["room_evidence"]["capacity"] == 260
    assert all(m["role"] == "midterm" and m["room_evidence"] is None for m in example[1:])
    assert example[0]["ug_catalog"]


def test_preparation_credit_and_times():
    assert len(check_business("12885", [])["missing_groups"]) == 2
    assert len(check_business("12885", ["ECON 311"])["missing_groups"]) == 1
    assert not check_business("12885", ["AP-IB Macro", "MMSS 211-1"])["missing_groups"]
    with pytest.raises(KeyError):
        check_business("13060", [])
    assert parse_schedule("- Thurs 12:00PM - 1:20PM") == ([["R", "12:00", "13:20"]], "timed")
    assert parse_schedule("- Sa, Su 10:00AM - 11:00AM")[0][0][0] == "SU"
    assert parse_schedule("- TBA") == ([], "tba")
    assert parse_schedule("")[1] == "unparsed"
