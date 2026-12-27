from collections import Counter
import os
import pytest

from . import austin, austin_cs312, austin_hb, austin_signature as sig


def test_direct_links_only():
    rows = {r["unique"]: r for r in sig.records()}
    assert len(rows) == 22 and "69185" not in rows
    assert all(r["eligibility"] is None and r["seats"] is None for r in rows.values())
    assert len([r for r in rows.values() if r["lecture_and_discussion_clocks"]]) == 3
    assert rows["67851"]["meetings"][1]["start"] == "12:00"
    assert rows["67852"]["meetings"][1]["start"] == "11:00"
    assert rows["67853"]["meetings"][1]["start"] == "13:00"
    assert rows["68572"]["meetings"][1]["start"] is None
    assert rows["68572"]["meetings"][1]["candidate_starts"] == ["14:00", "15:00", "16:00"]
    assert sig.summary()["with_timed_main_and_site"] == 13
    assert next(sig.progress_rows())["evidence_type"] == "real_partial"


def test_final_and_cs():
    exam = sig.final()
    assert not next(r for r in sig.records() if r["unique"] == "67474")["meetings"]
    cs = list(austin_cs312.exams())[-1]
    assert cs["date"] == exam["date"]
    assert max(exam["start"], cs["start"]) == "09:00"
    assert min(exam["end"], cs["end"]) == "10:00"


def test_asymmetric_sets():
    p, h = os.getenv("WFLA_AUSTIN_PRINT"), os.getenv("WFLA_AUSTIN_HB")
    if not p or not h:
        pytest.skip("Set WFLA_AUSTIN_PRINT and WFLA_AUSTIN_HB")
    rows, docs = austin.sections(p), austin_hb.sections(h)
    result = list(sig.crosswalk(rows, docs))
    assert Counter(r["presence"] for r in result) == {"print_only": 42, "index_only": 22}
    with pytest.raises(ValueError):
        list(sig.crosswalk(rows, [r for r in docs if r["unique"] != "68572"]))
