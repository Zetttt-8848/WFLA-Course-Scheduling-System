from datetime import date
from math import isclose

import pytest
from openpyxl import load_workbook

from . import activity_report as ar


def test_activity_totals_and_missing_values():
    sheets = ar.as_sheets()
    assert ar.verify(sheets) == {
        "阅读说明": 12, "MIT 课堂": 9, "MIT 组件": 12, "MIT 分班": 1,
        "UNC 年度": 2, "UNC 工作计划": 246, "UNC 教学量": 227, "UNC 本科指导": 190,
        "UNC 加总核对": 96, "UNC 跨表核对": 12, "UNC 另报活动": 1, "西北大学跨院": 36,
        "经济系学季": 120, "经济系年度": 5, "Cornell 学期": 3, "Cornell 大类": 18,
        "Cornell 组合": 3, "Cornell 复列": 4, "Brown 分母": 13,
        "UCI 分组路径": 11, "UCI 样本": 2, "来源索引": 43,
    }
    assert sheets["MIT 分班"][1][8:11] == [300, 240, 540]
    assert sum(r[8] for r in sheets["UNC 教学量"][1:] if r[2] == "分项") == 43
    assert sum(r[6] is None for r in sheets["UNC 本科指导"][1:] if r[2] == "分项") == 14
    assert sheets["Cornell 组合"][2][2:4] == [200980, 202757]
    assert sheets["Cornell 学期"][3][18] is None
    assert sum(r[4] is None for r in sheets["来源索引"][1:]) == 2
    sheets["西北大学跨院"][2][4] += 1
    with pytest.raises(ValueError):
        ar.verify(sheets)


def test_activity_roundtrip(tmp_path):
    path = tmp_path / "activity.xlsx"
    ar.export(path)
    wb = load_workbook(path)
    try:
        sheets = ar.as_sheets()
        assert wb.sheetnames == list(sheets)
        for title, rows in sheets.items():
            ws = wb[title]
            assert ws.freeze_panes == "B2"
            assert next(iter(ws.tables.values())).autoFilter.ref == ws.dimensions
            for actual, expected in zip(ws.rows, rows, strict=True):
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
