from copy import deepcopy
import os
import pytest

from . import austin, austin_cs312 as cs, austin_hb, austin_neuro


def test_dates_and_attempts():
    required = list(cs.exams())
    all_dates = list(cs.exams(include_retakes=True))
    assert len(required) == 3 and len(all_dates) == 6
    assert [e["weekday"] for e in required] == ["W", "W", "R"]
    assert all(e["room"] is None and len(e["listed_numbers"]) == 10 for e in all_dates)
    assert sum(e["optional_retake"] for e in all_dates) == 3
    assert cs.summary()["direct_links_with_verified_file"] == 7
    assert next(cs.progress_rows())["evidence_type"] == "real_partial"


def test_boundary_and_optional():
    sample = dict(unique="00001", meetings=[dict(index=2, dates=["2026-09-30", "2026-10-07"],
                                               start="17:30", end="18:30")])
    assert not list(cs.exam_conflicts(sample))
    sample["meetings"][0]["end"] = "18:31"
    assert len(list(cs.exam_conflicts(sample))) == 1
    assert len(list(cs.exam_conflicts(sample, include_retakes=True))) == 2
    sample["meetings"][0]["candidate_dates"] = ["2026-10-07"]
    assert not list(cs.exam_conflicts(sample))


def test_full_join():
    original = os.environ.get("WFLA_AUSTIN_PRINT")
    idx = os.environ.get("WFLA_AUSTIN_HB")
    if not (original and idx):
        pytest.skip("Provide WFLA_AUSTIN_PRINT and WFLA_AUSTIN_HB")
    rows = austin.sections(original)
    docs = austin_hb.sections(idx)
    evidence = list(cs.evidence(rows, docs))
    assert len(evidence) == 10
    assert {r["unique"] for r in evidence if r["location_change"]} == {"54920", "54945", "54950", "54955"}
    assert all(r["directly_checked"] for r in evidence if r["location_change"])
    before = deepcopy(next(r for r in rows if r["unique"] == "54920"))
    modified = next(r for r in cs.overlay(rows, docs) if r["unique"] == "54920")
    assert modified["meetings"][0]["building"] == "UTC"
    assert modified["meetings"][0]["room"] == "4.134"
    assert next(r for r in rows if r["unique"] == "54920") == before
    clashes = [d for r in austin_neuro.sections(rows) for d in cs.exam_conflicts(r)]
    assert [(d["affected"], d["component"], d["exam"]) for d in clashes] == [
        ("67885", 2, 1), ("67885", 2, 2)]
