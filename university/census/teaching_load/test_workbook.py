"""Match the public spreadsheet with the reviewed historical aggregates."""
from . import RELEASE
from .workbook_audit import audit


def test_public_journalism_workbook():
    assert audit(RELEASE / "journalism-teaching.xlsx") == {
        "tables": 5, "rows": 335, "formulas": 506,
    }
