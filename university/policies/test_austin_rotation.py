"""P85 sensitivity checks and optional replay of all verified registration numbers."""
from collections import Counter
import os

import pytest

from . import austin, austin_rotation as rotation


def sample():
    # Synthetic times in the observed 15-slot grid. No student or enrollment data.
    for group, _, first, second in rotation.LOCATION_RANGES:
        for day in "TWRF":
            for start in ("08:30", "11:00", "13:30", "16:00"):
                if day == "F" and start == "08:30":
                    continue
                for room in (first, second):
                    end = f"{int(start[:2])+2:02}:{start[3:]}"
                    yield dict(unique=f"{group}-{day}-{start}-{room}", group=group, page=0,
                               course="CH 104N" if group == 5849 else "CH 104M", special_pattern=False,
                               meets_with=False, meetings=[dict(days=day, start=start, end=end,
                               room=room, building="WEL", dates=austin.regular_dates(day))])


def test_holiday_sensitivity():
    assert rotation.statistics(sample()) == rotation.summary()
    a = list(rotation.expand(sample(), basis="calendar_week"))
    b = list(rotation.expand(sample(), basis="meeting_index"))
    assert len(a) == len(b) == 2520
    for calendar, actual in zip(a, b):
        if calendar["occurrence"] == 1:
            assert calendar["room"] == calendar["first_room"]
        assert (calendar["room"] != actual["room"]) == (calendar["date"] >= "2026-12-01")
        assert not ("2026-11-23" <= calendar["date"] <= "2026-11-28")
    assert all(pair["joint_registration"] is None for pair in rotation.pairs(sample()))


def test_ambiguous_or_missing_source_rejected():
    rows = list(sample())
    with pytest.raises(ValueError):
        list(rotation.pairs(rows[:-1]))
    with pytest.raises(ValueError):
        list(rotation.expand(rows, basis="unverified"))
    rows[1]["meetings"][0]["room"] = "2.110"
    with pytest.raises(ValueError):
        list(rotation.pairs(rows))


def test_full_calendar_if_local():
    path = os.environ.get("WFLA_AUSTIN_PRINT")
    if not path:
        pytest.skip("Provide authorized local projection in WFLA_AUSTIN_PRINT")
    rows = austin.sections(path)
    assert rotation.statistics(rows) == rotation.summary()
    assert Counter((r["first_meets_with"], r["second_meets_with"]) for r in rotation.pairs(rows)) == {
        (True, False): 75, (False, False): 15}
    section = [r for r in rotation.expand(rows, basis="calendar_week") if r["unique"] == "52515"]
    assert [r["room"] for r in section[:2]] == ["5.130", "2.110"]
    assert {r["partner"] for r in section} == {"52640"}
