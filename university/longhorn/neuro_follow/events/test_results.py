"""Public archive arithmetic. The separate local replay additionally checks concrete calendars."""

from __future__ import annotations

from collections import Counter
import csv

import pytest

from ....campus.runner import read
from . import BASE, STAGES, progress_rows
from .analysis import export, summarize
from .release import ARCHIVE, load
from .report import report


@pytest.fixture(scope="module")
def batch():
    return load()


@pytest.fixture(scope="module")
def results(batch):
    return summarize(batch)


def test_integrity_without_local_projections(batch):
    assert len(batch) == 24
    assert read(ARCHIVE)["payload"]["host"]["revision"] == "2cb924c84b1bc4ac90de5ccc0cb4eb959e460833"
    assert (BASE / "RESULTS.md").read_text("utf8") == report(batch)
    assert {len(p["evidence"]["listed"]) for p in batch} == {100}


def test_retention_even_when_some_policy_arms_do_not_recover(results):
    for stage in STAGES:
        stats = results["totals"][stage]
        assert (stats["cells"], stats["N"], stats["historically_unserved"]) == (216, 12960, 8712)
        assert stats["affected"] + stats["unaffected"] == 4248
        assert stats["recovered"] + stats["unresolved"] == stats["affected"]
        assert stats["held_over"] == 4248 - stats["unresolved"]
        assert stats["K"] == stats["held_over"] + stats["first_service"]
        assert stats["newly_unserved"] == stats["hard"] == 0
        assert sum(v for k, v in results["flow"][stage].items() if k in
                   ("unaffected", "pending", "waiting", "first_service", "recovered")) == stats["N"]
        assert stats["both"] == results["flow"][stage]["formerly_both"] + results["flow"][stage]["newly_both"]
        if stage != "residual":
            assert stats["first_service"] == 0
    assert results["totals"]["freeze"]["recovered"] == 0
    assert results["totals"]["ugs"]["unrelated_changed"] == 0
    for metric in ("recovered", "both", "held_over", "affected_both"):
        assert results["totals"]["reselect"][metric] == results["totals"]["residual"][metric]
    sums = results["cuts"]
    assert sums["fixed_CS_K"] == sums["relaxed_retained"] == sums["baseline"] == 4248
    assert sums["recovery_upper"] == sums["restored"] == 652
    assert sums["restricted_retained_unsupported"] == 2662
    assert sums["restricted_retained_shared_shortfall"] == 102
    assert sums["recovery_tight"] == sums["both_tight"] == 216
    assert results["totals"]["residual"]["first_service"] == 1400
    assert results["totals"]["residual"]["K"] == 2884
    assert results["totals"]["residual"]["unrelated_changed"] == 0
    assert sum(v["requests"] for (stage, _), v in results["joint"].items() if stage == "residual") == 3416
    assert sums["relaxed_both"] >= sums["restricted_both"] >= results["totals"]["residual"]["both"]


def test_exposure_and_ticket_bounds_are_diagnostics(results):
    events = results["event"]
    assert events["appointments"] == results["affected"]["residual", "p95_ticket"]["exposed"] == 1056
    assert results["affected"]["residual", "p95_review"]["exposed"] == 220
    assert events["protected"] == results["margins"]["zero"]["matched"] == 0
    assert events["appointments"] == events["clear"] + events["no_window"]
    assert events["options"] == events["blocked"] + events["choices"]
    assert sum(results["thresholds"].values()) + events["missing_supply"] == events["cases"]


def test_registry_excludes_formal_outcomes():
    entries = list(progress_rows())
    assert len(entries) == len({(r["run_id"], r["scenario_id"]) for r in entries}) == 864
    assert all(v["pass_95"] is v["instructor_load_p95"] is v["coverage"]["unverified_event_allocation"] is None
               and v["evidence_type"] == "public_simulation" for v in entries)
    for row in entries:
        item = row["coverage"]
        assert item["prior_K"] == min(row["N"], item["coverage_upper"])
        assert item["changed_teaching_periods"] == item["event_admissions_granted_in_model"] == 0
        assert row["K"] <= item["coverage_upper"] and row["recovered"] <= item["recovery_upper"]
        assert item["both"] <= item["both_upper"] <= item["earlier_clock_both_upper"]
        assert row["student_load_p95"] == (270 if row["K"] else None)


def test_complete_delimited_tables(batch, tmp_path):
    folder = tmp_path / "tables"
    sizes = export(batch, folder)
    assert sizes["service"] == sizes["cuts"] == 864
    assert sizes["workload"] == 864*2*8 and sizes["exposure"] == 864*6
    assert 216 <= sizes["tickets"] <= 648
    with (folder/"service.csv").open("r", encoding="utf-8-sig") as f:
        records = list(csv.DictReader(f))
    assert Counter(v["stage"] for v in records) == dict.fromkeys(STAGES, 216)
    assert all(v["pass_95"] == v["unverified_event_allocation"] == "" for v in records)
    assert sum(int(v["N"]) for v in records) == 12960*4
