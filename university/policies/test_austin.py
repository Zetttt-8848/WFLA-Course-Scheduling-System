"""Portable checks and an optional complete replay on an authorized local projection."""
from collections import Counter
from datetime import date
import os
import pytest

from . import austin as ut
from . import austin_print as extractor


def test_source_and_classification():
    expected = ut.summary()
    assert expected["ranks"] == {"lower": 3772, "upper": 4034, "graduate": 3434, "unresolved": 419}
    assert sum(expected["divisions"].values()) == sum(expected["ranks"].values()) == 11659
    assert expected["undergraduate_number_rank"]["linked_numbers"] == 2401
    assert next(ut.progress_rows())["evidence_type"] == "real_partial"
    assert ut.rank_units("M 408D", "natural_sciences") == ("lower", 4)
    assert ut.rank_units("C S 379L", "natural_sciences") == ("upper", 3)
    assert ut.rank_units("MUS 612B", "fine_arts") == ("lower", 3)
    assert ut.rank_units("COM 679HA", "communication") == ("upper", 3)
    assert ut.rank_units("MED 700MK", "dell_medical") == (None, None)
    assert ut.rank_units("DEV 300W", "undergraduate_college") == (None, 3)
    assert ut.rank_units("M 333", "natural_sciences", noncredit=True) == ("upper", 0)
    assert ut.rank_units("LAW 621XY", "law")[1] is None
    assert [ut.standing(i) for i in (0, 29, 30, 59, 60, 89, 90)] == [
        "freshman", "freshman", "sophomore", "sophomore", "junior", "junior", "senior"]
    for value in (-1, 33.2, True):
        with pytest.raises(ValueError):
            ut.standing(value)


def test_print_clock_and_days():
    for label, result in (("800 - 930", ("08:00", "09:30")), ("1100 - 1200", ("11:00", "12:00")),
                          ("1100 - 1230P", ("11:00", "12:30")), ("1230 - 200P", ("12:30", "14:00")),
                          ("100 - 230P", ("13:00", "14:30")), ("700 - 900P", ("19:00", "21:00")),
                          ("800 - 500P", ("08:00", "17:00"))):
        assert extractor._clock(label) == result
    assert extractor._days("TTH") == "TR"
    assert extractor._days("MTWTHF") == "MTWRF"
    assert extractor._days("TH") == "R"
    assert extractor._time_location("PAI 4.08") == (None, None, "PAI", "4.08")
    assert extractor._time_location("600 - 900P") == ("18:00", "21:00", None, None)
    for days in ("TT", "H", "X"):
        with pytest.raises(ValueError):
            extractor._days(days)
    for clock in ("865 - 930", "900 - 800", "900 - 1300", "900-1000", "TBA"):
        with pytest.raises(ValueError):
            extractor._clock(clock)


def test_regular_calendar():
    assert len(ut.regular_dates("MTWRF")) == 70
    assert ut.regular_dates("M")[0] == "2026-08-24"
    assert ut.regular_dates("M")[-1] == "2026-12-07"
    assert "2026-09-07" not in ut.regular_dates("M")
    assert "2026-11-26" not in ut.regular_dates("R")
    assert ut.regular_dates(None) is None
    with pytest.raises(ValueError):
        ut.regular_dates("TTH")


def test_no_link_or_teacher_imputation():
    labels = {}
    sample = dict(division="natural_sciences", course="M 408D", group=1, header_page=1,
                  unique="00001", title="EXAMPLE", note="Meets with M 408C. Restricted.",
                  lines=[((1, 0, 101), {"staff": "ANON, Q"}, None),
                         ((2, 1, 200), {"time": "930 - 1100 ABC 1.111"}, "TTH"),
                         ((2, 1, 208), {"time": "XYZ 1.222"}, None)])
    s = extractor._section(sample, labels)
    assert s["teachers"] == ["P00001"]
    head, second = s["meetings"]
    assert head["start"] is None and second["teachers"] == []
    assert second["start"] == "09:30" and second["days"] == "TR"
    assert second["room"] == "1.111" and s["unattached_rooms"][0]["room"] == "1.222"
    assert not s["same_as"] and s["meets_with"] and s["restriction_notice"]
    assert b"ANON" not in extractor.serialize([s])
    assert extractor._staff("TRUNCATED", labels) == ([], "incomplete_label")
    assert extractor._staff("ANON, Q", labels)[0] == s["teachers"]


def test_unknown_version_rejected(tmp_path):
    fake = tmp_path / "fake"
    fake.write_bytes(b"not approved")
    with pytest.raises(ValueError):
        ut.sections(fake)
    with pytest.raises(FileExistsError):
        extractor.write_new(fake, b"x")


def test_local_replay_when_supplied():
    path = os.environ.get("WFLA_AUSTIN_PRINT")
    if not path:
        pytest.skip("Provide authorized local projection in WFLA_AUSTIN_PRINT")
    rows = ut.sections(path)
    assert ut.statistics(rows) == ut.summary()
    assert len(set(r["unique"] for r in rows)) == len(rows) == 11659
    assert sum(len(r["meetings"]) for r in rows) == 14243
    dayless_times = Counter()
    for r in rows:
        for m in r["meetings"]:
            if m["index"] > 1:
                assert not m["teachers"]
            if m["days"]:
                assert m["dates"] and m["start"] < m["end"]
                assert all(ut.DAYS[date.fromisoformat(d).weekday()] in m["days"] for d in m["dates"])
            elif m["start"]:
                dayless_times[r["unique"]] += 1
    assert dayless_times == {"21485": 1, "34400": 1, "34420": 1}
    example = next(r for r in rows if r["unique"] == "58605")
    assert example["course"] == "M 408D"
    assert [(m["days"], m["start"], m["end"]) for m in example["meetings"]] == [
        ("MWF", "12:00", "13:00"), ("TR", "11:30", "12:30")]
