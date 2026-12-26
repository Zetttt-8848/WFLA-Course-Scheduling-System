"""The original trials remain reproducible when later code changes objectives."""
from copy import deepcopy
import pytest

from .congestion import prove,hall
from .results import load,progress_rows,replay,build,registered_followup


def test_fig_archive_is_complete_and_not_full_evidence():
    rows=list(progress_rows())
    assert len(rows)==38 and all(r["pass_95"] is None and r["hard_violations"]==0 for r in rows)
    assert all(r["K"]*100<95*r["N"] for r in rows)
    assert len(list(registered_followup()))==18


def test_missing_room_cut_and_replayed_physical_plan():
    case,mode,ws,wt,record=next(row for row in load() if row[1]=="physical")
    d=build(case)
    plan,a,proof=replay(d,record,mode,ws,wt)
    assert a["K"]==840 and a["N"]==1320 and proof["upper"]==860
    rows=prove(d,record["K_by_fig"])
    assert sum(r["conditional_upper"] for r in rows)==840
    cut=next(r["proof"] for r in rows if r["fig"]=="FIG-48")
    assert cut["date"]=="2026-09-03" and cut["minute"]==870
    assert len(cut["sections"])==4 and len(cut["rooms"])==3
    bad=deepcopy(record)
    bad["K_by_fig"][0]+=1
    with pytest.raises(ValueError,match="disagrees"):
        replay(d,bad,mode,ws,wt)


def test_hall_cut_may_require_multiple_augmentations():
    assert hall({"a":{"1","2"},"b":{"1"},"c":{"2","3"}}) is None
    c=hall({"a":{"1","2"},"b":{"1"},"c":{"2"},"d":{"4","5"}})
    assert c==dict(sections=["a","b","c"],rooms=["1","2"])
