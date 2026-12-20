from .inventory import inventory, keyed, report
from .baseline.replay import population


def test_missingness_is_preserved():
    rows = list(inventory())
    assert len(rows) == len(population())
    assert all(x["undergraduates"] and x["official_pass"] is None for x in rows)
    assert all(x["student_requests"] is None and x["qualified_staff_hours"] is None for x in rows)
    assert sum(bool(x["batch_sections"]) for x in rows)==4
    assert keyed("census/reconciliation.json")["duke.edu"]["fields_requiring_review"]==["52.0000"]


def test_export_preserves_secondary_major_and_overlapping_counts(tmp_path):
    from openpyxl import load_workbook
    report(tmp_path)
    wb=load_workbook(tmp_path/"coverage.xlsx",read_only=True)
    try:
        rows=[r for r in wb["MIT 专业与年级"].values if r[0]=="Fall 2026" and r[4]=="全表合计"]
        assert [(r[1],r[12]) for r in rows]==[("primary",4466),("secondary",379)]
        assert sum(r[1] for r in list(wb["旧样本校历核对"].values)[1:])==1483
        assert any(r[:5]==("Fall 2024","by_college","Georgia Tech","全体本科",20592)
                   for r in wb["Georgia Tech 年级与师资"].values)
    finally:
        wb.close()
