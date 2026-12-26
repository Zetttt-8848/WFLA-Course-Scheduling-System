from datetime import date
import os
import pytest

from . import austin, austin_hb, austin_tip as tip


def test_one_way_link():
    assert tip.missing_corequisite(["58750", "67950"]) == ["58750"]
    assert not tip.missing_corequisite(["58760", "67960"])
    assert not tip.missing_corequisite(["67955"])
    rules = list(tip.requirements())
    assert len(rules) == 6 and all(r["reverse_required"] is None for r in rules)
    assert sum(r["source_pages"][0] == 2 for r in rules) == 4
    assert tip.missing_corequisite(["58775", "67285"]) == ["58775"]
    for r in rules:
        for support in r["one_of"]:
            assert not tip.missing_corequisite([r["unique"], support])
    assert tip.conditions()["automatic_score_exception"] is None
    assert next(tip.progress_rows())["evidence_type"] == "real_partial"


def test_exam_dates_and_boundaries():
    events = list(tip.exams())
    assert len(events) == 7 and all(date.fromisoformat(d["date"]).weekday() == 4 for d in events)
    assert all(d["room"] is None for d in events)
    assert all(d["numbers"] == ["58750", "58755"] for d in events)
    sample = dict(unique="00000", meetings=[dict(index=1, dates=["2026-09-25"], start="09:00", end="10:00")])
    assert not list(tip.overlaps(sample))
    sample["meetings"][0]["end"] = "11:01"
    assert [d["phase"] for d in tip.overlaps(sample)] == ["individual", "group"]


def test_full_edition_links():
    original, links = os.getenv("WFLA_AUSTIN_PRINT"), os.getenv("WFLA_AUSTIN_HB")
    if not original or not links:
        pytest.skip("Set WFLA_AUSTIN_PRINT and WFLA_AUSTIN_HB")
    rows, docs = austin.sections(original), austin_hb.sections(links)
    assert tip.verify(rows, docs) == {"own_math": 6, "linked_ugs": 6}
    clashes = list(tip.paired_overlaps(rows))
    assert [(r["math"], r["ugs"]) for r in clashes] == [("58770", "67955"), ("58770", "67960")]
    assert all(len(r["dates"]) == 28 and r["syllabus_overlap_end"] == "10:50" for r in clashes)
    assert len(list(tip.seminars(rows))) == 17
    with pytest.raises(ValueError):
        tip.verify(rows, [d for d in docs if d["unique"] != "67960"])
    with pytest.raises(ValueError):
        list(tip.seminars([r for r in rows if r["unique"] != "49955"]))
