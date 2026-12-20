from openpyxl import load_workbook

from .replay import population, payload, build


def test_legacy_scope_is_separate():
    data = payload()
    assert len(population()) == 41  # frozen 2027 list only
    assert sum(len(s["majors"]) for s in data["schools"]) == 97
    assert sum(all(m["years"]) for s in data["schools"] for m in s["majors"]) == 79
    assert len(data["detail"]) == 1483
    assert len({(x["id"],x["subject"],x["ref"]) for x in data["detail"]}) == 1465
    assert sum(not x["start"] for x in data["detail"]) == 116
    assert sum(r["cases"] for r in data["benchmark"]) == 289824


def test_portable_archive(tmp_path):
    build(tmp_path, quick=True)
    wb = load_workbook(tmp_path / "baseline.xlsx", read_only=True, data_only=True)
    try:
        assert len(wb.sheetnames) == 11
        assert wb.worksheets[8].max_row == 1484
        assert list(wb.worksheets[9].values)[3][3:6] == (1056, 871, 1012)
    finally:
        wb.close()
    assert "__DATA__" not in (tmp_path / "explorer.html").read_text(encoding="utf8")
