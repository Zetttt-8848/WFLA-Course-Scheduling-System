"""Check the conditional time menu independently before solving."""
from collections import Counter
from datetime import date

from ..campus.choices import occurrence
from .day_trials import parents
from .rest_menu import expand,bounds
from .rest_trials import registered


def test_secondary_experiment_has_all_prior_weight_pairs_once():
    cells=list(registered())
    assert len(cells)==len({c["scenario_id"] for c in cells})==66
    assert all(c["status"]=="registered" and c["N"]>0 and "pass_95" not in c for c in cells)


def test_alternate_preserves_contact_every_week_and_excludes_midday_exceptions():
    _,_,_,doc,prior,check,_=next(parents())
    baseline=bounds(doc,prior,check)
    assert baseline["student"]["all"]["p95_floor"]==720
    assert baseline["instructor"]["all"]["p95_floor"]==525
    assert baseline["instructor"]["all"]["at_or_above"]==7
    changed,plan,a=expand(doc,prior,check)
    relaxed=bounds(changed,plan,a)
    assert relaxed["instructor"]["all"]["p95_floor"]==480
    assert relaxed["student"]["active"]["p95_floor"]==720
    assert a["events"]==check["events"]
    sessions=0
    for s in changed["sections"]:
        if s.get("locked") or s["component"]!="LEC":
            continue
        sid=s["id"]
        sessions+=1
        original=s["options"][0]
        old=check["events"][sid]
        for o in s["options"][1:]:
            assert dict(o,id=original["id"],pattern=original["pattern"])==original
            t,=changed["patterns"][o["pattern"]]
            assert t["days"]=="WF" and t["omit"]==["2026-09-02"]
            if old[0][2]-old[0][1]==75:
                assert t["start"] in {"08:00","14:30","16:00"}
            new=occurrence(t,changed["calendar"])
            assert len(new)==len(old)==27
            assert (Counter(date.fromisoformat(x).strftime("%G-%V") for x in new)
                    ==Counter(date.fromisoformat(x[0]).strftime("%G-%V") for x in old))
    assert sessions==59
