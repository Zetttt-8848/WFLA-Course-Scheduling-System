import os
import pytest

from . import austin, austin_hb, austin_exceptions as ex


def test_exception_scope():
    cancelled = list(ex.omissions())
    assert len({(e["unique"], e["date"], e["component"]) for e in cancelled}) == 68
    assert len(list(ex.revised())) == 11
    assert sum(e["arrival"] is not None for e in ex.exceptions()) == 2
    assert next(ex.progress_rows())["evidence_type"] == "real_partial"
    with pytest.raises(ValueError):
        ex.overlay([], [], clocks="automatic")


def test_projection_with_sites():
    p, h = os.getenv("WFLA_AUSTIN_PRINT"), os.getenv("WFLA_AUSTIN_HB")
    if not p or not h:
        pytest.skip("Set WFLA_AUSTIN_PRINT and WFLA_AUSTIN_HB")
    rows, docs = austin.sections(p), austin_hb.sections(h)
    before = {x["unique"]: x for x in ex.overlay(rows, docs, clocks="print")}
    after = {x["unique"]: x for x in ex.overlay(rows, docs, clocks="syllabus")}
    assert len(list(ex.dated(before["67535"]))) == 42
    assert len(list(ex.dated(after["67535"]))) == 28
    assert after["69000"]["meetings"][0]["start"] == "09:00"
    assert len(after["69000"]["meetings"][0]["dates"]) == 22
    assert len(after["69000"]["meetings"][1]["dates"]) == 13
    assert not after["67710"]["meetings"][0]["room"]
    days = {m["date"]: m for m in ex.dated(after["67480"])}
    assert days["2026-09-23"]["building"] == "RLP"
    assert days["2026-09-30"]["room"] is None
    assert days["2026-10-21"]["student_start"] == "08:25"
    assert days["2026-10-21"]["start"] == "08:30"
    assert days["2026-10-19"]["building"] == "GDC"
    assert sum(len(m.get("omissions", [])) for r in after.values() for m in r["meetings"]) == 68
    with pytest.raises(ValueError):
        ex.overlay(before.values(), docs, clocks="print")
