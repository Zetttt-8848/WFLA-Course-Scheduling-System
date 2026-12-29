"""Release tests for the protected time changes on both populations."""
from copy import deepcopy

import pytest

from ..campus.schema import Invalid
from . import protected_clocks_progress as evidence
from . import protected_clocks_study as study


@pytest.fixture(scope="module")
def packet():
    measured = evidence.load()
    assert study.table(measured) == study.TABLE.read_text("utf8")
    return measured


def test_all_registered_sources_stay_separate(packet):
    rows = list(evidence.progress_rows())
    assert len(rows) == len(packet["registration"]["units"]) == 8
    assert all(row["evidence_type"] == "synthetic" and row["pass_95"] is None for row in rows)
    assert len({row["scenario_id"] for row in rows}) == 8
    missing, = [r for r in rows if r["K"] is None]
    assert missing["status"] == "no_source_witness" and missing["N"] == 50_000
    assert missing["coverage"]["status"] == "UNKNOWN"
    assert all(missing[k] is None for k in ("student_load_p95", "instructor_load_p95",
                                           "runtime_s", "hard_violations"))
    assert all(r["K"] == r["N"] and r["hard_violations"] == 0 and not r["coverage"]["primary"]
               for r in rows if r is not missing)


def test_secondary_change_is_not_a_primary_improvement(packet):
    row = packet["results"]["50000-connected"]["result"]
    comparison = row["revised"]["comparison"]
    assert not comparison["both_primary_improved"]
    assert row["diagnostic"]["delta"]["edits"] == 119
    assert comparison["student"]["daily_guard"]["improved_count"] == 7400
    assert comparison["instructor"]["daily_guard"]["improved_count"] == 29
    assert comparison["student"]["paired"]["gap_minutes"]["difference"]["total"] == -4_525_500
    for role, size, peak in (("student",50000,480), ("instructor",1500,240)):
        p = comparison[role]
        assert p["common"] == size
        assert p["paired"]["peak"]["before"]["p95"] == p["paired"]["peak"]["after"]["p95"] == peak
        assert p["paired"]["adjacent_high"]["difference"]["total"] == 0


@pytest.mark.parametrize("field", ["peak", "loss", "burden", "new_people", "removed", "claim", "padding"])
def test_remove_relabel_and_uncorroborated_changes_fail(packet, field):
    checked = deepcopy(packet)
    r = checked["results"]["10000-connected"]["result"]
    student = r["revised"]["comparison"]["student"]
    if field == "peak":
        student["paired"]["peak"]["difference"]["min"] = -1
    elif field == "loss":
        student["daily_guard"]["worse"] = 1
    elif field == "burden":
        r["diagnostic"]["delta"]["early"] -= 1
    elif field == "new_people":
        student["daily_guard"]["improved_count"] = 10001
    elif field == "removed":
        del checked["results"]["50000-blind"]
    elif field == "padding":
        checked["results"]["50000-blind"]["timing"]["proposal_s"] = 0
    else:
        r["pass_95"] = True
    with pytest.raises(Invalid):
        evidence.reconcile(checked)
