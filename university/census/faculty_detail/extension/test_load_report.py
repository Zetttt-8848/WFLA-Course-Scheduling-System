from datetime import date
from math import isclose

from openpyxl import load_workbook
import pytest

from . import load_report as lr


def test_scoped_annual_and_historical_tables():
    data = lr.as_sheets()
    assert lr.verify(data) == {
        "阅读说明": 7, "年度学分": 41, "年度人数": 861, "年度核对": 656, "USC 入学": 28, "USC 工程": 18,
        "USC 化工": 24, "Michigan 共选": 5, "Michigan 周负荷": 8, "匿名首学期": 6, "匿名组合": 30,
        "匿名组件对": 86, "来源索引": 21,
    }
    assert sum(r[5] is None for r in data["年度人数"][1:]) == 57
    assert sum(r[8] == 0 for r in data["年度核对"][1:]) == 554
    assert sum(r[6] is None for r in data["USC 入学"][1:]) == 1
    assert sum(r[6] == "<1%" for r in data["USC 入学"][1:]) == 7
    assert data["Michigan 共选"][-1][2:6] == [9090, None, 3468, 5622]
    assert sum(r[4] is None for r in data["来源索引"][1:]) == 2
    data["匿名组合"][1][0] = "example.edu"
    with pytest.raises(ValueError):
        lr.verify(data)


def test_load_book_roundtrip(tmp_path):
    out = tmp_path / "course-load.xlsx"
    lr.export(out)
    wb = load_workbook(out)
    try:
        for name, table in lr.as_sheets().items():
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
