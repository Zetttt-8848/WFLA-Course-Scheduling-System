from collections import Counter

import pytest

from .protect_ledger import rows,progress_rows
from .protect_run import read, ARCHIVE, PRIOR, validate, baseline, audit
from .protect_model import profiles, optimize
from .econ_check import eligible
from .econ_follow import grid


def test_personal_guard_comparison_discloses_tradeoffs():
    report=read(ARCHIVE)
    data=list(rows(report,read(PRIOR)))
    assert len(data)==90
    assert all(x["peak_worse"]==x["adjacent_worse"]==x["days_worse"]==0 for x in data)
    assert not any(x["any_deterioration"] for x in data if x["guards"]=="all")
    assert sum(x["any_deterioration"] for x in data if x["guards"]=="days")==16
    assert sum(x["any_deterioration"] for x in data if x["guards"]=="transitions")==4
    assert sum(x["days_better"]>0 for x in data if x["priority"]=="days")==18
    stages=Counter(t["status"] for p in report["payload"]["records"] for r in p["runs"] for t in r["log"]["stages"])
    assert stages=={"OPTIMAL":306}
    assert all(x["pass_95"] is None and x["evidence_type"]=="public_simulation" for x in progress_rows())


def test_guard_candidate_metrics_are_rebuilt_independently_and_members_cannot_drop():
    case,runs=list(grid(read(PRIOR)))[-3]
    group=("ECON 100A","ECON 140")
    reference=eligible(group,case["gap"],case["policy"])[0]
    trial=profiles(group,case["gap"],case["policy"])
    assert reference and set(trial)==set(reference)
    for k,(ids,values) in trial.items():
        assert set(ids)==set(reference[k][0]) and values==reference[k][1]
    start=baseline(case,runs["balance"])
    proposal,log=optimize(case,start[0],"all","days")
    score=audit(case,"all","days",start,proposal,log)
    assert score["K"]==4780 and score["measures"]["days"]["better"]>0
    assert not any(x["worse"] for x in score["measures"].values())
    proposal[next(i for i,v in enumerate(proposal) if v)]=""
    with pytest.raises(ValueError):
        audit(case,"all","days",start,proposal,log)
