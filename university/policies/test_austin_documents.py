from hashlib import sha256
from io import BytesIO
import json
import os

import pytest
from . import austin_documents as audit, austin_hb


def test_receipt_rules():
    mock = b"%PDF-1.7\nbody\n%%EOF\n"
    assert audit._receipt(BytesIO(mock)) == sha256(mock).hexdigest()
    for fragment in (b"", b"<html>", b"%PDF-1.7\n"):
        with pytest.raises(ValueError):
            audit._receipt(BytesIO(fragment))
    with pytest.raises(ValueError):
        audit._id("https://example.invalid/1/")
    with pytest.raises(ValueError):
        audit._NoRedirect().redirect_request(None, None, 302, None, {}, "")
    assert next(audit.progress_rows())["evidence_type"] == "real_partial"


def test_document_crosswalk(tmp_path):
    hb = os.getenv("WFLA_AUSTIN_HB")
    if not hb:
        pytest.skip("Set WFLA_AUSTIN_HB")
    docs = austin_hb.sections(hb)
    members = list(audit.status(docs))
    assert len(members) == 671 and sum(m["pdf_checked"] for m in members) == 580
    assert all(m["schedule_verified"] is None for m in members)
    out = tmp_path/"audit.jsonl"
    # A synthetic PDF marker only, verifying partial overlap and duplicates.
    (tmp_path/"17399112.pdf").write_bytes(b"%PDF-1.7\n%%EOF\n")
    assert audit.collect(hb, out, local_directory=tmp_path) == 1
    first = audit.audit(docs, out)
    assert not first["baseline_match"] and first["covered_numbers"] == 3
    assert first["original_intersection"] == 1
    with pytest.raises(FileExistsError):
        audit.collect(hb, out, local_directory=tmp_path)
    row = json.loads(out.read_text(encoding="utf8"))
    with out.open("a", encoding="utf8") as stream:
        stream.write(json.dumps(row)+"\n")
    with pytest.raises(ValueError):
        audit.audit(docs, out)


def test_observed_receipts():
    hb = os.getenv("WFLA_AUSTIN_HB")
    receipts = os.getenv("WFLA_AUSTIN_DIGESTS")
    if not hb or not receipts:
        pytest.skip("Set WFLA_AUSTIN_HB and WFLA_AUSTIN_DIGESTS")
    results = audit.audit(austin_hb.sections(hb), receipts)
    assert results["baseline_match"]
    assert results["covered_numbers"] == 580
    assert results["distinct_files"] == 139
    assert results["original_status_by_number"] == {
        "file_received": 572, "transport_incomplete": 15, "external_unverified": 74,
        "text_unclear": 8, "size_limit": 2}
