"""Reject unreviewed versions even when the optional PDF runtime is absent."""
import sys

import pytest

from . import access_check, eligibility_check, external, penn_check, source_check


@pytest.mark.parametrize("call,match", [
    (lambda raw: access_check.verify("training", raw, access_check.load()), "PDF digest mismatch"),
    (eligibility_check.extract, "Author PDF changed"),
    (lambda raw: external.verify("AEA", raw), "Different paper edition"),
    (lambda raw: penn_check.verify(penn_check.load(), "2024-25", raw), "version and source"),
    (lambda raw: source_check.verify_article(raw, source_check.load()), "publication changed"),
])
def test_reject_before_loading_optional_reader(call, match, monkeypatch):
    monkeypatch.setitem(sys.modules, "pymupdf", None)
    with pytest.raises(ValueError, match=match):
        call(b"other publication")
