import os
from collections import Counter

import pytest

from . import austin, austin_hb, austin_finals, austin_bio_flex as flex


def test_lecture_switch_only_outside_exams():
    prior = {u for event in austin_finals.finals() for u in event["numbers"]}
    final_ids = [u for event in flex.finals() for u in event["numbers"]]
    assert len(final_ids) == len(flex.HOME) == 18
    assert set(final_ids) == set(flex.HOME)
    assert not set(final_ids) & prior
    assert [e["days"] for e in flex.finals()] == ["F", "S", "F"]
    for u, home in flex.HOME.items():
        reg = flex.registration(u)
        assert u in reg["final"]["numbers"]
        assert reg["discussion_attendance_required"] is False
        assert reg["quiz_dates"] is reg["registration_substitution"] is None
        options = list(flex.choices(u))
        assert len(options) == 120
        assert len({e["date"] for e in options}) == 42
        assert len({e["date"] for e in options if e["possible_quiz"]}) == 14
        assert Counter(e["start"] for e in options if e["midterm"]) == {home: 3}
        assert {e["date"] for e in options if e["midterm"]} == flex.MIDTERMS
        assert all(e["available"] is None for e in options)


def test_screen_and_conservation():
    mid, wed = "2026-09-14", "2026-09-16"
    blocker = [{"date": day, "start": "11:00", "end": "12:00"} for day in (mid, wed)]
    rows = list(flex.screen("51545", blocker))
    assert not any(e["clock_clear"] for e in rows if e["date"] == mid)
    assert [e["start"] for e in rows if e["date"] == wed and e["clock_clear"]] == ["12:00", "14:00"]
    with pytest.raises(ValueError):
        list(flex.screen("51545", [{"date": wed}]))
    shifts = [("51545", {wed: "12:00"}), ("51550", {wed: "12:00"}), ("51595", {wed: "14:00"})]
    delta = list(flex.daily_load_delta(shifts))
    assert [e["delta"] for e in delta] == [-2, 1, 1]
    assert all(e["remaining_capacity"] is None for e in delta)
    for day, clock in [(mid, "14:00"), ("2026-09-07", "12:00"), (wed, "13:00")]:
        with pytest.raises(ValueError):
            list(flex.daily_load_delta([("51545", {day: clock})]))


def test_bio_join():
    p, h = os.getenv("WFLA_AUSTIN_PRINT"), os.getenv("WFLA_AUSTIN_HB")
    if not p or not h:
        pytest.skip("Set WFLA_AUSTIN_PRINT and WFLA_AUSTIN_HB")
    rows, docs = austin.sections(p), austin_hb.sections(h)
    assert flex.verify(rows, docs)
    with pytest.raises(ValueError):
        flex.verify(rows, [x for x in docs if x["unique"] != "51545"])
