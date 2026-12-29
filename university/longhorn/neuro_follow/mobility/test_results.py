"""Published counts, conditional-only status and the integral three-claim argument."""

import csv
from collections import Counter

import pytest

from ....campus.runner import read
from . import BASE, KEYS
from .analysis import analyze, export
from .release import ARCHIVE, load, rows
from .report import report


@pytest.fixture(scope="module")
def panels():
    return load()


def test_archive_and_report(panels):
    assert read(ARCHIVE)["payload"]["host"]["revision"] == "9e4cdd371f7070d099c5eeba0d1ead3aa57ab612"
    assert len(panels) == 24 and all(len(panel["cells"]) == 9 for panel in panels)
    assert (BASE / "RESULTS.md").read_text("utf8") == report(panels)
    records = [row for panel in panels for row in rows(panel)]
    assert len(set(v["scenario_id"] for v in records)) == len(records) == 216
    assert all(v["pass_95"] is None and v["evidence_type"] == "public_simulation" and
               v["coverage"]["seats_verified"] is None and v["coverage"]["event_authorizations"] is None
               and v["instructor_load_p95"] is None for v in records)
    assert all(v["N"] == v["K"] + v["coverage"]["still_waiting"] + v["coverage"]["earlier_unresolved"]
               and v["K"] == v["coverage"]["retained"] + v["coverage"]["newly_assigned_total"]
               for v in records)


def test_all_claims_and_paired_individuals(panels):
    summary = analyze(panels)
    assert summary["proof"] == {(q, 17, 58, 1142, 2, 1, 1, 3*q, 3): n for q, n in ((1, 12), (8, 8), (16, 4))}
    totals = summary["summary"]
    assert totals["N"] == 12960 and totals["K"] == 2884 and totals["headroom"] == 140
    assert totals["timely"] == totals["closed"] == 216 and totals["threshold"] == 4
    assert totals["unresolved"] + totals["recovered"] == totals["affected"] == 3416
    assert totals["old_first"] + totals["waiting"] == totals["originally_unserved"] == 8712
    assert all(v is None for v in summary["fresh"].values())
    assert len(summary["stages"]) == 4 and all(v["cases"] == 6 and v["q"] == 35 for v in summary["stages"].values())
    for label, n in dict(first=1484, all=1484, unaffected=832, recovered=652, supplied=1400).items():
        for kind in KEYS:
            changes = summary["paired"][label][kind]
            assert changes["before"]["n"] == changes["after"]["n"] == n
            assert label == "first" or changes["worse"] == 0
            assert label in ("first", "all") or changes["equal"] == n
    assert summary["paired"]["first"]["long_gaps"]["worse"] == 652
    for panel in panels:
        for cell in panel["cells"]:
            assert cell["edits"] == []
            if cell["proof"] is not None:
                assert cell["proof"]["initial"]["upper"] == cell["q"] > 0
                assert cell["proof"]["selected"]["prices"] == [[1, 1], [42, 1], [45, 1]]
                assert cell["proof"]["selected"]["upper"] == 0


def test_export_keeps_missingness_and_full_grid(panels, tmp_path):
    folder = tmp_path / "audit"
    assert export(panels, folder) == dict(service=216, matched=8640, cuts=432)
    with (folder / "service.csv").open(encoding="utf-8-sig", newline="") as handle:
        entries = list(csv.DictReader(handle))
    assert Counter(int(row["headroom"]) for row in entries) == {0: 192, 1: 12, 8: 8, 16: 4}
    assert all(row["actual_95"] == row["seats_verified"] == row["event_authorizations"] == ""
               and row["additional"] == row["upper_additional"] == "0" for row in entries)
