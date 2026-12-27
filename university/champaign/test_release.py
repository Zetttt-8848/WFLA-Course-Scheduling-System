"""Exercise the independent daily replay and detect corrupted late results."""
from copy import deepcopy
import pytest
from .audit import Rejected
from .ledger import progress_rows, summaries
from .run import inspect


def test_full_illinois_calendar_and_every_closure():
    a = inspect(full=True)
    rows = list(progress_rows())
    assert len(rows)==1+(309+41+1)*3
    assert all(r["K"] is r["N"] is r["pass_95"] is None for r in rows)
    assert all(not r.get("recovered") and not r.get("affected") for r in rows)
    data = list(summaries(a,"test"))
    assert len(set((r["scenario"],r["policy"]) for r in data))==1053
    assert sum(r["affected_min"] for r in data if r["scenario"].startswith("room/") and
               r["policy"]=="campus")==a["observations"]["unique_min"]
    late = [r for r in data if not r["within_limits"]]
    assert len(late)==3 and all(r["delivered_min"] is None for r in late)
    assert sum(r["delivered_min"] or 0 for r in data if r["scenario"].startswith("building/") and
               r["policy"]=="campus")==2893785


def test_room_data_cannot_launder_a_timing_failure_or_unknown_person_denominator():
    original = inspect()
    trial = next(t for t in original["trials"] if not t["plans"][-1]["within_limits"])
    for field,val in (("within_limits",True),("total_seconds",float("nan")),("peak_mib",-1)):
        fake = deepcopy(trial)
        fake["plans"][-1][field] = val
        with pytest.raises(Rejected):
            list(summaries(dict(trials=[fake]),"changed"))

def test_building_report_covers_every_case_and_marks_late_ones():
    from .publish import table
    from .calendar import HERE
    result = table(inspect())
    assert result==(HERE/"BUILDINGS.md").read_text("utf8")
    assert result.count("Over budget")==3 and result.count("No dated occupancy")==9
    assert len([row for row in result.splitlines() if row.startswith("|")])==43
