import os
import pytest
from . import austin, austin_hb, austin_lab_index as idx


def test_denominators():
    s = idx.summary()
    assert s["verified_wet_first"] + s["verified_dry_first"] + len(idx.UNREAD) == 140
    assert sum(s["status_counts"].values()) == 150
    assert s["confirmed_group_assignments"] == 0
    assert next(idx.progress_rows())["evidence_type"] == "real_partial"


def test_full_digest_audit(tmp_path):
    p, h = os.getenv("WFLA_AUSTIN_PRINT"), os.getenv("WFLA_AUSTIN_HB")
    if not p or not h:
        pytest.skip("Set WFLA_AUSTIN_PRINT and WFLA_AUSTIN_HB")
    rows, docs = austin.sections(p), austin_hb.sections(h)
    assert idx.validate(rows, docs, os.getenv("WFLA_AUSTIN_DIGESTS")) == idx.summary()
    records = list(idx.review(rows, docs))
    assert all(r["assigned_group"] is None and r["section_to_group"] is None for r in records)
    assert {r["unique"] for r in records if r["status"] == "incomplete_response"} == idx.UNREAD
    empty = tmp_path/"empty.jsonl"
    empty.write_text("", encoding="utf8")
    with pytest.raises(ValueError):
        idx.validate(rows, docs, empty)
