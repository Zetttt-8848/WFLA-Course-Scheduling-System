import os
import pytest

from . import austin, austin_hb, austin_neuro, austin_updates as rev


def test_scope():
    changes = list(rev.changes())
    assert rev.summary()["edits_by_course"] == {"M 408C": 7, "BIO 311C": 29}
    assert len({r["unique"] for r in changes}) == 36
    assert sum(e["eligible_for_default_overlay"] for e in changes) == 26
    assert rev.summary()["missing_rooms_with_evidence"] == 6
    assert [e["unique"] for e in rev.additions()] == ["51593", "51594"]
    assert all(not e["complete"] and e["discussion"] is None for e in rev.additions())
    assert next(rev.progress_rows())["evidence_type"] == "real_partial"


def test_frozen_editions():
    p, h = os.getenv("WFLA_AUSTIN_PRINT"), os.getenv("WFLA_AUSTIN_HB")
    if not p or not h:
        pytest.skip("Set WFLA_AUSTIN_PRINT and WFLA_AUSTIN_HB")
    original, docs = austin_neuro.sections(austin.sections(p)), austin_hb.sections(h)
    by_id = {r["unique"]: r for r in rev.overlay(original, docs)}
    assert len(by_id) == 703 and "51594" not in by_id
    assert by_id["51580"]["meetings"][0]["start"] == "11:00"
    assert len(by_id["51365"]["meetings"][0]["dates"]) == 28
    assert by_id["51365"]["meetings"][1]["document_page"] == 3
    assert by_id["51770"]["meetings"][1]["room"] == "2.132"
    assert by_id["58470"]["meetings"][1]["room"] == "3.124"
    assert by_id["51485"]["meetings"][0]["contact_end"] == "10:50"
    assert by_id["51485"]["meetings"][0]["end"] == "11:00"
    checked = list(rev.review(original, docs))
    overlaps = [e for e in checked if e["mixed_version_overlap"]]
    assert [e["unique"] for e in overlaps] == ["51580", "51585"]
    assert all(e["hypothetical_only"] and len(e["mixed_version_overlap"][0]["dates"]) == 14 for e in overlaps)
    assert next(r for r in original if r["unique"] == "51770")["meetings"][1]["room"] is None
    with pytest.raises(ValueError):
        rev.overlay(by_id.values(), docs)
    with pytest.raises(ValueError):
        rev.overlay(original, [d for d in docs if d["unique"] != "51594"])
