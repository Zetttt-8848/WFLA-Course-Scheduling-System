from collections import Counter
from datetime import date
import os
import pytest

from . import DAYS, austin, austin_finals as exam, austin_hb


def test_grid_is_not_an_assignment():
    templates = list(exam.templates())
    assert len(templates) == 36
    assert sum(e["kind"] == "uniform" for e in templates) == 12
    assert all(e["room"] is None and e["assignment"] is None for e in templates)
    assert all(e["days"] == DAYS[date.fromisoformat(e["date"]).weekday()] for e in templates)
    assert exam.default_window("TR", "13:15") is None
    assert exam.default_window("TR", "13:15", allow_nearest=True)["matched"] == "14:00"
    assert exam.default_window("TR", "19:15", allow_nearest=True) is None
    with pytest.raises(ValueError):
        exam.default_window("MWF", "9:00")


def test_syllabus_clocks_and_incomplete_evidence():
    assert exam.summary()["covered_numbers"] == 48
    pending = {u for e in exam.unresolved() for u in e["numbers"]}
    assert len(pending) == 30
    assert all(not pending.intersection(e["numbers"]) for e in exam.finals())
    assert exam.review(["58460", "58465"])["known_intervals"] == 1
    audit = exam.review(["58460", "51655", "58775"])
    assert audit["unresolved_numbers"] == ["58775"]
    assert audit["overlaps"] == [dict(first=["58460"], second=["51655"], date="2026-12-11",
                                      start="13:00", end="15:00")]
    assert exam.conflict_policy("regular", "uniform") == "attend_regular_use_uniform_makeup"
    assert exam.conflict_policy("syllabus", "uniform") == "confirm_types_and_contact_course"
    assert next(exam.progress_rows())["evidence_type"] == "real_partial"


def test_public_edition_crosswalk():
    p, h = os.getenv("WFLA_AUSTIN_PRINT"), os.getenv("WFLA_AUSTIN_HB")
    if not p or not h:
        pytest.skip("Set WFLA_AUSTIN_PRINT and WFLA_AUSTIN_HB")
    rows, docs = austin.sections(p), austin_hb.sections(h)
    result = list(exam.compare(rows, docs))
    assert Counter(r["agrees"] for r in result) == {True: 38, False: 10}
    assert {r["course"] for r in result if not r["agrees"]} == {"C S 312"}
    with pytest.raises(ValueError):
        list(exam.compare(rows, [d for d in docs if d["unique"] != "51485"]))
