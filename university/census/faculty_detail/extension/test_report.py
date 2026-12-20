"""Regression cases for the frozen 12-institution faculty workbook."""
import pytest

from ... import faculty_report as report


def test_distinct_cells_and_scale():
    r = report.build()
    assert len(r.terms) == 12
    assert len(r.cells) == 4781 and len(r.sources) == 68
    assert sum(row["value"] is not None for row in r.cells) == 3038
    assert len(r.differences) == 427
    assert all(x["url"].startswith("https://") and (x["value"] is None) == bool(x["missing"])
               for x in r.cells)
    assert {x["school_id"] for x in r.cells} == set(report.TARGETS) | {"ucop.edu"}
    siebel = next(x for x in r.cells if x["term"] == "FY 2026-2027" and x["unit"] == "FTE"
                  and x["column"] == "Faculty" and x["entity"].startswith("Siebel School"))
    assert siebel["value"] == 142.37 and "Pay+Department" in siebel["url"]
    assert any(x["school_id"] == "ucla.edu" and x["unit"] == "FTE" and x["value"] == 4458.1
               for x in r.cells)
    assert sum(x["value"] == 0 for x in r.cells) > 0
    r.cells.append(r.cells[0])
    with pytest.raises(ValueError):
        r.verify()


def test_all_periods_and_controls_in_sheets():
    r = report.build()
    sheets = report.as_sheets(r)
    assert len(sheets["逐校概览"]) == 13
    assert len(sheets["人员长表"]) == 1 + len(r.cells)
    assert all(len(row) == len(rows[0]) for rows in sheets.values() for row in rows)
    for school, value in (("gatech.edu", 78), ("rice.edu", 0.7), ("mit.edu", 139),
                          ("stanford.edu", 58), ("bu.edu", 2)):
        assert any(x["school_id"] == school and x["delta"] == value for x in r.differences)
    assert all(x["delta"] == 0 for x in r.differences if x["school_id"] == "yale.edu")
