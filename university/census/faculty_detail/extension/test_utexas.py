import pytest

from ..common import digest
from . import utexas as ut


def test_excluded_medical_and_no_imputation():
    d = ut.read(ut.FILE)
    assert sum(x["coverage"]["reported_colleges"] for x in ut.progress_rows()) == 162
    assert all(x["coverage"]["campus_total"] is None for x in ut.progress_rows())
    assert d["facts"]["2026"]["Engineering"] == 382
    assert d["facts"]["2026"]["Natural Sciences"] == 692
    assert d["facts"]["2026"]["Information"] is None
    assert d["include_medical_school"] is False


def test_reject_backfill_or_untested_total():
    d = ut.read(ut.FILE)
    for n in (0, 1, 4):
        d["facts"]["2026"]["Information"] = n
        d["sources"]["dashboard"]["selected_sha256"] = digest(d["facts"])
        with pytest.raises(ValueError, match="masking"):
            ut.validate(d)
    d["published_total"] = 0
    with pytest.raises(ValueError, match="scope"):
        ut.validate(d)
