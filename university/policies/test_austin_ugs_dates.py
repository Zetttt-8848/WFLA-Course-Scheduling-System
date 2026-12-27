from datetime import date
import os
import pytest

from . import austin, austin_hb, austin_ugs_dates as modes


def test_grouped_calendar():
    source = list(modes.calendar())
    assert len(source) == len({d["date"] for d in source}) == 42
    assert set(austin.regular_dates("TRF")) - {d["date"] for d in source} == {"2026-11-03"}
    conflict = source[-1]
    assert date.fromisoformat(conflict["date"]).weekday() == 0
    assert date.fromisoformat(conflict["alternative_date"]).weekday() == 1
    assert modes.summary()["roles"]["writing_release"] == 6
    assert modes.summary()["roles"]["discussion"] == 10
    assert next(modes.progress_rows())["evidence_type"] == "real_partial"


def test_extra_sessions_never_exempt_a_conflict():
    assert [date.fromisoformat(e["date"]).weekday() for e in modes.campus_events()] == [4, 4, 6, 5]
    assert all(e["room_key"] is None and e["capacity"] is None for e in modes.campus_events())
    assert modes.attendance()["automatic_registration_conflict_waiver"] is None
    assert sum(modes.attendance()["monthly_minimum"].values()) == 6


def test_edition_and_projection_choices():
    p, h = os.getenv("WFLA_AUSTIN_PRINT"), os.getenv("WFLA_AUSTIN_HB")
    if not p or not h:
        pytest.skip("Set WFLA_AUSTIN_PRINT and WFLA_AUSTIN_HB")
    rows, docs = austin.sections(p), austin_hb.sections(h)
    assert modes.verify(rows, docs)
    for day in modes.ORIENTATION:
        for case in ("hold_both", "use_tuesday", "use_calendar_date"):
            result = modes.projections(rows, first=day, november=case, clock="hold_90")
            target = next(r for r in result if r["unique"] == "68715")
            a, b = target["meetings"]
            assert len(a["dates"]) == (14 if case == "hold_both" else 13)
            assert len(b["dates"]) == 10
            assert set(a["dates"]) & set(modes.ORIENTATION) == {day}
            assert ("2026-11-02" in a["dates"]) == (case != "use_tuesday")
            assert ("2026-11-03" in a["dates"]) == (case != "use_calendar_date")
            assert next(r for r in result if r["unique"] == "68710")["meetings"][0]["days"] == "TR"
    result = modes.projections(rows, first="2026-08-25", november="use_tuesday",
                               clock="contact_50", include_related=True)
    first = next(r for r in result if r["unique"] == "68710")["meetings"][0]
    assert first["end"] == "10:20" and first["room_end"] == "11:00"
    with pytest.raises(ValueError):
        modes.projections(rows, first="2026-08-26", november="use_tuesday", clock="hold_90")
