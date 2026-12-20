from datetime import date
from math import isclose

from openpyxl import load_workbook
import pytest

from . import course_report as cr


def test_course_review_tracks_scope_and_discrepancy():
    sheets = cr.as_sheets()
    assert cr.verify(sheets) == {
        "阅读说明": 7, "逐校最新": 41, "班量档": 672, "班量核对": 96, "Dartmouth 分季": 160,
        "Brown 修课": 95, "Brown 课程": 23, "Brown 年级": 88, "来源索引": 78,
    }
    assert sum(row[1] == 2025 for row in sheets["逐校最新"][1:]) == 38
    assert sum(row[3] is not None for row in sheets["逐校最新"][1:]) == 31
    assert sum(row[4] is None for row in sheets["Brown 年级"][1:]) == 4
    assert sum(row[4] is None for row in sheets["Dartmouth 分季"][1:] if row[1] == "分项") == 22
    assert sum(row[2] == "ECON0110" and row[5] == "不相容" for row in sheets["Brown 课程"][1:]) == 1
    sheets["Brown 课程"][1][-1] = "https://invalid.example"
    with pytest.raises(ValueError):
        cr.verify(sheets)


def test_course_book_reloads_numeric_data_and_sources(tmp_path):
    out = tmp_path / "courses.xlsx"
    cr.export(out)
    wb = load_workbook(out)
    try:
        for name, table in cr.as_sheets().items():
            ws = wb[name]
            assert ws.freeze_panes == "B2"
            assert next(iter(ws.tables.values())).autoFilter.ref == ws.dimensions
            for actual, expected in zip(ws.rows, table, strict=True):
                for cell, value in zip(actual, expected, strict=True):
                    assert cell.data_type != "f"
                    if isinstance(value, str) and value.startswith("https://"):
                        assert cell.hyperlink.target == value
                    elif isinstance(value, date):
                        assert cell.value.date() == value
                    elif isinstance(value, float):
                        assert isclose(cell.value, value, rel_tol=1e-14)
                    else:
                        assert cell.value == value
    finally:
        wb.close()
