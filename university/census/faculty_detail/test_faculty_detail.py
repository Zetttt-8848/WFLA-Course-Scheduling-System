from copy import deepcopy

import pytest

from . import inspect, progress_rows, schools
from .common import read
from . import gatech, illinois, rice


def test_three_primary_sources_reconcile_offline():
    assert {"gatech.edu", "rice.edu", "illinois.edu"} <= set(schools())
    rows = list(progress_rows())
    assert len(rows) >= 5 and len({(r["school_id"], r["term"]) for r in rows}) == len(rows)
    assert all(r["evidence_type"] == "real_partial" and r["status"] == "reference_only" for r in rows)
    assert all("K" not in r and "N" not in r and "pass_95" not in r for r in rows)


def test_illinois_two_denominators_and_drift():
    data = read("illinois.edu.json")
    assert len(illinois.validate(data)) == 3
    assert len(data["sources"]) == 41 and all("https://" in s["url"] for s in data["sources"].values())
    unit = data["facts"]["FY 2026-2027"]
    assert unit["home_college"]["reported"][-1] == 3897
    assert unit["pay_college"]["reported"][-1] == 364284
    assert unit["pay_department"]["reported"] is None
    label = "Siebel School of Computing and Data Science"
    assert unit["pay_department"]["rows"][label][-1] == 14237
    assert unit["pay_department"]["rows"][label][data["columns"].index("Postdoc")] > 0
    unit["pay_department"]["rows"][label][0] += 1
    unit["pay_department"]["rows"][label][-1] += 1
    with pytest.raises(ValueError, match="Source mismatch"):
        illinois.validate(data)


def test_illinois_csv_rejects_wrong_filter_and_precision():
    header = "Compare FTE,Fiscal Year,Comparison for Tooltip,% of Total Job Fte,Job Fte\n"
    body = "\n".join(f"Faculty,{year},Employee Group,100%,143.7" for year in illinois.YEARS)
    raw = (header + body).encode()
    assert illinois.extract(raw, "FTE", illinois.GROUP)[illinois.YEARS[-1]]["Faculty"] == 14370
    with pytest.raises(ValueError):
        illinois.extract(raw, "FTE", illinois.RANK)
    with pytest.raises(ValueError):
        illinois.extract(raw.replace(b"143.7", b"143.701"), "FTE", illinois.GROUP)


def test_gt_disagrees_with_other_official_series():
    d = read("gatech.edu.json")
    diff = d["disclosure_minus_factbook"]
    assert not d["usable_as_calibration_target"]
    assert diff["faculty"]["Institute Total"] == 78
    assert diff["tenured_or_track"]["Institute Total"] == [0, 3, 4, 2, 9]
    assert d["facts"]["tenured_or_track"]["College of Lifetime Learning"] == [None, 1, None, None, 1]
    d["facts"]["faculty"]["College of Computing"] -= 1
    with pytest.raises(ValueError):
        gatech.validate(d)


def test_rice_no_backfill_and_disagreement_retained():
    data = read("rice.edu.json")
    assert data["facts"]["Other Divisions"][1] is None
    assert data["balance"]["visible_sums_tenths"] == [2464, 5863, 8327]
    assert data["balance"]["visible_minus_headline_tenths"] == 7
    data["facts"]["Other Divisions"][1] = 0
    with pytest.raises(ValueError):
        rice.validate(data)


def test_mit_cross_listed_appointments_and_manual_replay(monkeypatch):
    from . import mit
    from .common import digest
    d = read("mit.edu.json")
    guard = inspect("mit.edu", replay=True)
    assert guard["replay"] is False and ".mit <folder>" in guard["manual_recheck"]
    assert [r["reconciled_professors"] for r in guard["tables"]] == [1080, 1089, 1090]
    assert [r["shared"] for r in guard["tables"]] == [136, 141, 139]
    example = {}
    for year in mit.EDITIONS:
        row = d["facts"][f"{year}-10"]
        schools = zip(mit.SCHOOLS, row["school_counts"])
        roles = zip(mit.STAFF, row["instructional_staff"])
        example[f"{year+1}.txt"] = "\n".join([
            f"{row['reported_professors']:,} Faculty (professors of all ranks)",
            f"Distribution of Faculty by School/College, October {year}",
            *[f"| {label} | {count:,} |" for label, count in schools],
            f"* {row['engineering_and_computing_shared']} faculty shared between units, included in both counts",
            f"Instructional Staff, October {year}",
            *[f"| {label} | {count:,} |" for label, count in roles],
        ])
    example["2025.txt"] = example["2025.txt"].replace("139 faculty", "One-hundred thirty-nine faculty")
    with monkeypatch.context() as m:
        m.setattr(mit.Path, "read_text", lambda self, encoding: example[self.name])
        m.setattr(mit, "read", lambda name: d)
        assert mit.replay_text("example") == guard["tables"]
        example["2025.txt"] = example["2025.txt"].replace("included in both counts", "")
        with pytest.raises(ValueError):
            mit.replay_text("example")
    d["facts"]["2022-10"]["engineering_and_computing_shared"] = 0
    d["sources"]["2022-10"]["selected_sha256"] = digest(d["facts"]["2022-10"])
    with pytest.raises(ValueError, match="2022-10"):
        mit.validate(d)
