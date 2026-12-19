"""Exercise portable CSV data entry, CLI reports and independent replay."""
import csv
import json
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

from repair import verify
from repair.__main__ import EXAMPLE, main
from repair.csv_io import load_csv


def test_default_demo_runs_as_a_module():
    completed = subprocess.run(
        [sys.executable, "-m", "repair"], cwd=Path(__file__).resolve().parents[1],
        check=True, stdout=subprocess.PIPE, timeout=30,
    )
    result = json.loads(completed.stdout)
    assert result["status"] == "OPTIMAL"
    assert result["direct"]["status"] == "INFEASIBLE"
    assert result["metrics"] == dict(retimed=0, changed=2, student_periods=30, distance=0)
    assert [(c["id"], c["old_room"], c["room"], c["direct"]) for c in result["changes"]] == [
        ("L-20", "R-A", "R-B", True), ("L-10", "R-B", "R-C", False)
    ]
    assert verify(load_csv(EXAMPLE), result) == []


def test_report_and_input_roundtrip(tmp_path, capsys):
    main(["--problem"])
    encoded = capsys.readouterr().out
    assert json.loads(encoded) == load_csv(EXAMPLE)
    source = tmp_path / "case.json"
    source.write_text(encoded, encoding="utf-8-sig")
    out = tmp_path / "results"
    main([str(source), "--out", str(out)])
    report = out / "report.json"
    main([str(EXAMPLE), "--check", str(report)])
    with (out / "changes.csv").open(encoding="utf-8-sig", newline="") as stream:
        changes = list(csv.DictReader(stream))
    assert len(changes) == 2 and changes[0]["new_period"] == "1"
    assert changes[1]["impact"] == "配合调整"
    assert changes[1]["size"] == "10"
    saved = report.read_bytes()
    for path in (source, out, tmp_path):
        with pytest.raises(SystemExit) as failure:
            main([str(source), "--out", str(path)])
        assert failure.value.code == 2
    assert source.read_text(encoding="utf-8-sig") == encoded
    assert report.read_bytes() == saved
    result = json.loads(saved)
    result["changes"][0]["room"] = "R-C"
    report.write_text(json.dumps(result), encoding="utf-8")
    with pytest.raises(SystemExit):
        main([str(EXAMPLE), "--check", str(report)])


@pytest.mark.parametrize("file,original,invalid", [
    ("calendar", "days,periods", "days,days"),
    ("calendar", "1,4,2", "1,4,2,1"),
    ("calendar", "1,4,2", "1,4,5"),
    ("rooms", "R-C,12", "R-A,12"),
    ("rooms", "R-C,12", "R-C,-1"),
    ("events", "L-20", " L-20"),
    ("events", "L-20", "L-10"),
    ("events", "T-1;G-1", "T-1;;G-1"),
    ("events", "T-1;G-1", "T-2;G-1"),
    ("events", "D1P1", "D1P5"),
    ("events", "D1P1", "D1P2"),
    ("events", "R-B;R-C,0", "R-B;R-C,2"),
    ("events", "R-B;R-C,0", "R-B;R-X,0"),
    ("availability", "outage", "blocked"),
    ("availability", "outage", "unknown"),
    ("availability", "room:R-A", "room:R-D"),
    ("availability", "1,1", "1,0"),
])
def test_bad_spreadsheet_entries_are_rejected(tmp_path, file, original, invalid):
    source = shutil.copytree(EXAMPLE, tmp_path / "inputs")
    path = source / f"{file}.csv"
    text = path.read_text(encoding="utf-8")
    assert original in text
    path.write_text(text.replace(original, invalid, 1), encoding="utf-8-sig")
    with pytest.raises(ValueError):
        load_csv(source)


def test_no_fabricated_schedule_when_unsolved(tmp_path):
    source = shutil.copytree(EXAMPLE, tmp_path / "inputs")
    for status, seconds in [("UNKNOWN", "0"), ("INFEASIBLE", "2")]:
        out = tmp_path / status
        if status == "INFEASIBLE":
            path = source / "events.csv"
            path.write_text(path.read_text(encoding="utf-8").replace(",0\n", ",1\n"), encoding="utf-8")
        main([str(source), "--seconds", seconds, "--out", str(out)])
        report = out / "report.json"
        assert json.loads(report.read_bytes())["status"] == status
        assert not (out / "changes.csv").exists()
        with pytest.raises(SystemExit):
            main([str(source), "--check", str(report)])


def test_authorized_retiming_and_spreadsheet_protection(tmp_path):
    source = shutil.copytree(EXAMPLE, tmp_path / "inputs")
    (source / "calendar.csv").write_text("days,periods,breaks\n2,4,2\n", encoding="utf-8")
    (source / "rooms.csv").write_text("room,capacity\n+R,22\n", encoding="utf-8")
    (source / "availability.csv").write_text(
        "type,resource,day,period\noutage,T-1,1,1\n", encoding="utf-8")
    path = source / "events.csv"
    path.write_text(path.read_text(encoding="utf-8").splitlines()[0] +
                    "\n=1+2,1,1,1,+R,20,T-1,D1P1;D2P3,,0\n", encoding="utf-8")
    out = tmp_path / "run"
    main([str(source), "--out", str(out)])
    with (out / "changes.csv").open(encoding="utf-8-sig", newline="") as stream:
        change, = csv.DictReader(stream)
    assert change["id"] == "'=1+2" and change["new_room"] == "'+R"
    assert (change["new_day"], change["new_period"]) == ("2", "3")
    report = json.loads((out / "report.json").read_bytes())
    assert report["changes"][0]["id"] == "=1+2"
    assert report["direct"]["status"] == report["status"] == "OPTIMAL"
    assert report["metrics"] == dict(retimed=1, changed=1, student_periods=20, distance=6)
    with pytest.raises(SystemExit):
        main([str(EXAMPLE), "--check", str(out / "report.json")])


def test_reject_duplicate_json_keys(tmp_path):
    path = tmp_path / "case.json"
    path.write_text('{"days":1,"days":2}', encoding="utf-8")
    with pytest.raises(SystemExit):
        main([str(path), "--out", str(tmp_path / "results")])
    assert not (tmp_path / "results").exists()
