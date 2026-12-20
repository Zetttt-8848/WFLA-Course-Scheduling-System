from datetime import date
from math import isclose

from openpyxl import load_workbook
import pytest

from . import margin_report as book


def test_denominators_and_controls():
    sheets = book.as_sheets()
    assert book.verify(sheets) == {
        "阅读说明": 6, "注册": 221, "人员分类": 52, "UCLA 工资": 40, "Dartmouth 专业": 829, "差额": 445, "来源索引": 17,
    }
    assert sum(r[2] for r in sheets["注册"][1:] if r[0] == book.U and r[1] == "2026-fall"
               and r[4].startswith("Undergraduate") and r[5] == "Total") == 33764
    assert sum(r[2] is None for r in sheets["Dartmouth 专业"][1:] if r[1] == "声明专业") == 47
    assert sum(r[2] for r in sheets["Dartmouth 专业"][1:] if r[0] == "2026" and r[1] == "分部合计") == 2374
    assert any(r[5:7] == [-1e-9, "FTE"] for r in sheets["差额"][1:])
    assert any(r[5:7] == [1247, "人"] for r in sheets["差额"][1:])
    sheets["UCLA 工资"][1][-1] = "https://invalid.example"
    with pytest.raises(ValueError):
        book.verify(sheets)


def test_filtered_workbook_roundtrip(tmp_path):
    path = tmp_path / "populations.xlsx"
    book.export(path)
    sheets = book.as_sheets()
    wb = load_workbook(path)
    try:
        assert wb.sheetnames == list(sheets)
        for title, rows in sheets.items():
            ws = wb[title]
            assert ws.freeze_panes == "B2" and len(ws.tables) == 1
            assert next(iter(ws.tables.values())).autoFilter.ref == ws.dimensions
            for values, cells in zip(rows, ws.rows, strict=True):
                for value, cell in zip(values, cells, strict=True):
                    assert cell.data_type != "f"
                    if isinstance(value, date):
                        assert cell.value.date() == value
                    elif isinstance(value, str) and value.startswith("https://"):
                        assert cell.hyperlink.target == value
                    elif isinstance(value, float):
                        assert isclose(value, cell.value, rel_tol=1e-14)
                    else:
                        assert value == cell.value
    finally:
        wb.close()
