import pytest

from . import inspect, yale
from .common import digest, read


def test_yale_three_snapshots_and_scope():
    d = read("yale.edu.json")
    reports = inspect("yale.edu")["tables"]
    assert [x["units"] for x in reports] == [64, 66, 67]
    assert [x["non_employee_appointees"] for x in reports] == [943, 994, 994]
    assert d["facts"]["W054-PDF"]["2026-27"] == [3737, 3055, 121, 6913]
    cells = d["facts"]["W054-CSV"]["2026-27"]
    cs = next(r for r in cells if r[1] == "Computer Science")
    assert cs[3:] == [22, 16, None, 11, 5, None, None]
    econ = next(r for r in cells if r[2] == "Economics")
    assert econ[3:] == [38, 11, None, 21, 1, 5, None]
    assert len([n for rows in d["facts"]["W054-CSV"].values()
                for row in rows for n in row[3:] if n is not None]) == 723


def test_csv_controls_and_pdf_disagreement_are_fatal():
    for key, message in (("W054-CSV", "W054 and W055"), ("W055-PDF", "university totals")):
        d = read("yale.edu.json")
        data = d["facts"][key]
        if key.endswith("CSV"):
            data["2026-27"][0][3] += 1
        else:
            data["2026-27"][-1] -= 1
        d["sources"][key]["selected_sha256"] = digest(data)
        with pytest.raises(ValueError, match=message):
            yale.validate(d)


def test_csv_blank_absence_and_duplicate_cells():
    header = ",".join(yale.HEADERS["W054"]) + "\n"
    row = "2024-25,Test school,,,Visiting,Research,6\n"
    data = yale.extract((header + row).encode(), "W054")
    assert data["2024-25"][0][3:] == [None] * 6 + [6]
    with pytest.raises(ValueError, match="repeated"):
        yale.extract((header + row * 2).encode(), "W054")
    with pytest.raises(ValueError, match="dimensions"):
        yale.extract((header + row.replace("Visiting", "Other")).encode(), "W054")
