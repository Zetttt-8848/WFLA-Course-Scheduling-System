import pytest

from . import cross_report as cr


def test_all_controls_and_measure_units():
    sheets = cr.as_sheets()
    stats = cr.verify(sheets)
    assert len(stats) == 8 and stats["来源索引"] == 12
    assert stats["Michigan 专业"] == 1158 and stats["Michigan 注册对照"] == 409
    assert stats["Yale 登记"] == 378 and stats["差额"] == 226
    assert stats["Illinois 教学与学籍"] == 570 and stats["任职人头"] == 440
    assert sum(row[2] for row in sheets["Michigan 专业"][1:] if row[0] == "FA 2026") == 36606
    assert sum(row[2] for row in sheets["Yale 登记"][1:] if row[0] == "2026" and row[6] == "分项") == 3855
    il = {r[4]: r[2:4] for r in sheets["Illinois 教学与学籍"][1:] if r[0] == "2025-2026"}
    assert il["6351"] == [28.7, "百分数"] and il["6447"] == [1285753, "IU"]
    assert il["1428"] == [308.8, "FTE"] and il["162A"] == [314, "人"]
    assert sum(row[2] is None for row in sheets["任职人头"][1:]) == 33
    assert any(row[5:7] == [0.1, "百分点"] for row in sheets["差额"][1:])


def test_source_and_cell_alignment():
    sheets = cr.as_sheets()
    sheets["Michigan 专业"][1][-1] = "https://invalid.example/"
    with pytest.raises(ValueError):
        cr.verify(sheets)
