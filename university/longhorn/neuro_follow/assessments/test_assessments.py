"""Check all earlier selections and keep confirmed and optional activity burdens separate."""

from collections import Counter
from copy import deepcopy
import csv

import pytest

from . import BASE, progress_rows
from .audit import export, index, inspect, load, overlaps
from .catalog import TITLES, LECTURES
from .__main__ import tables


@pytest.fixture(scope="module")
def report():
    return inspect(load())


def test_document_scope():
    row, = progress_rows()
    assert row["pass_95"] is None and row["status"] == "reference_only" and "N" not in row
    assert row["coverage"] == dict(selected_registration_numbers=42, html_links=4, pdf_links=25,
                                   different_pdfs=17, missing_index_numbers=1,
                                   actual_exam_room_and_seat_inventory=None)


@pytest.mark.parametrize("mode", ["omitted", "duplicate", "web_pdf", "truncated", "campus"])
def test_bad_index(mode):
    source = deepcopy(load())
    files = source["sources"]
    if mode == "omitted":
        del files["no_url"]
    elif mode == "duplicate":
        files["17399111"]["slots"][0] = files["17399112"]["slots"][0]
    elif mode == "web_pdf":
        files["8ybzocju5"]["sha256"] = "0"*64
    elif mode == "truncated":
        files["17399113"]["pages"] = 2
    else:
        source["pass_95"] = True
    with pytest.raises(ValueError):
        index(source)
    with pytest.raises(ValueError):
        inspect(source)


def test_paired_totals_and_dates(report):
    assert tables(load(), report) in (BASE / "README.md").read_text("utf8")
    t = report["totals"]
    assert t["demand"] == 12960 and t["served"] == 2884 and len(report["usages"]) == 42
    assert sum(t[k] for k in TITLES) == sum(report["usages"].values()) == 17304
    assert sum(t[k] for k in LECTURES) == 2884
    assert [t[f"clocks_{i}"] for i in range(7)] == [0, 670, 1430, 784, 0, 0, 0]
    assert t["primary_pair_minutes"] == 0 and t["retake_pair_minutes"] == 60*t["retake_clash"] == 14520
    assert t["retake_cases"] == 38 and t["same_day_bio_calc"] == 784 and t["tentative"] == 806
    assert t["untimed"] == 1964 and t["contradiction"] == 352 and t["absent"] == 280
    assert [t[k] for k in LECTURES] == [918, 976, 110, 250, 560, 70]
    grid = report["grid"]
    assert len(grid) == 216 and sum(v["served"] == 0 for v in grid) == 42
    assert all(v["N"] == v["served"] + v["unserved"] and v["pass_95"] is None for v in grid)
    met = [v for v in grid if 100*v["served"] >= 95*v["N"]]
    assert len(met) == 4
    assert [sum(v[k] for v in met) for k in ("served", "tentative", "recording_note", "choice", "contradiction")] == [
        48, 48, 40, 8, 8]


def test_non_overlapping_endpoints_and_repeated_clock():
    def appt(start, end, day="2026-12-14"):
        return {"date": day, "start": start, "end": end}
    first, next_one = appt("08:00", "10:00"), appt("10:00", "12:00")
    assert overlaps([first, next_one]) == 0
    assert overlaps([first, appt("09:00", "11:00")]) == 60
    assert overlaps([first, appt("09:00", "11:00", "2026-12-10")]) == 0
    assert overlaps([first, first, first]) == 360
    with pytest.raises(ValueError):
        overlaps([appt("10:00", "10:00")])


def test_export_keeps_zero_cases(report, tmp_path):
    path = tmp_path / "results.csv"
    export(path, report["grid"])
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 216 and all(r["pass_95"] == "" and r["evidence_type"] == "public_simulation" for r in rows)
    assert Counter(r["served"] for r in rows)["0"] == 42
