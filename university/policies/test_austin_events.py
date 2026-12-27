import os
import pytest

from . import austin, austin_events as ev, austin_hb


def test_shared_windows_not_duplicated():
    assert len(list(ev.series())) == 4
    assert ev.summary()["numbers"] == 18
    assert sum(ev.venue()["fixed_seat_counts"]) == 997
    assert ev.venue()["listed_capacity"] == 1007 and ev.venue()["event_limit"] is None
    assert not {e["unique"] for e in ev.requirements()} & {e["unique"] for e in ev.review()}
    assert all(e["numbers"] == ["67980", "67985"] and e["room"] is None for e in ev.extra_events())
    assert next(ev.progress_rows())["evidence_type"] == "real_partial"


def test_course_link_and_exam_boundary():
    rows = [dict(unique=u, meetings=[]) for u in ("68985", "54920")]
    result = list(ev.screen(rows))
    assert [e["blocked_by_clock"] for e in result] == [False, False, False, True]
    assert result[2]["flags"][0]["relation"] == "adjacent"
    assert all(not e["travel_checked"] for e in result)
    assert not list(ev.screen([dict(unique="67315", meetings=[])]))


def test_frozen_sources():
    p, h = os.getenv("WFLA_AUSTIN_PRINT"), os.getenv("WFLA_AUSTIN_HB")
    if not p or not h:
        pytest.skip("Set WFLA_AUSTIN_PRINT and WFLA_AUSTIN_HB")
    rows, docs = austin.sections(p), austin_hb.sections(h)
    assert ev.verify(rows, docs)
    by_number = {r["unique"]: r for r in rows}
    overlay = {r["unique"]: r for r in ev.overlay(rows)}
    for e in ev.displaced():
        u, i, day = e["unique"], e["index"]-1, e["date"]
        assert day in by_number[u]["meetings"][i]["dates"]
        assert day not in overlay[u]["meetings"][i]["dates"]
    with pytest.raises(ValueError):
        ev.overlay(overlay.values())
    selected = list(ev.screen([by_number["68985"], by_number["54920"]]))
    assert [e["blocked_by_clock"] for e in selected] == [False, False, True, True]
    assert {f["relation"] for f in selected[2]["flags"]} == {"adjacent", "overlap"}
    assert [e["date"] for e in ev.screen([by_number["67605"]])] == [ev.TUE, ev.TUE]
