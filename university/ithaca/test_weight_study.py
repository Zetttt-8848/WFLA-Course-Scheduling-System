"""Exercise the checkpoint and certificate gates without downloading any source data."""
from copy import deepcopy
from itertools import combinations

import pytest

from . import projection as p, weight_study as study
from . import coloring
from .audit import rebuild


def toy():
    rows = list(combinations(range(24),2)) + list(combinations(range(24,48),2))
    rows.extend((i,i+24) for i in range(24))
    flags = ["0"]*len(rows)
    return coloring.build(rows,flags,"joint"),rebuild(rows,flags,"joint"),tuple(range(24))


def test_full_delivery_replay_and_tamper_rejection():
    g,ref,basis=toy()
    for rule in ("anchored","core"):
        case=dict(scope="joint",count=48,rule=rule)
        record=p.timed(study,g,ref,basis,case)
        p.status(record,case,study)
        assert record["in_time"]
        r=record["result"]
        assert r["proof"]["exact"] and r["interval"]==[24,31]
        assert study.execute(g,ref,basis,case,record=r)==r
        for k in ("W","ceiling","B","attained","prior","improvement"):
            bad=deepcopy(r)
            bad["proof"][k]=bad["proof"][k]+(1 if k!="W" else 1_000_000)
            with pytest.raises(ValueError):
                study.check(bad,case)
        for k,v in (("elapsed_ns",90_000_000_001),("peak_mib",1025),("pass_95",False),("K",0)):
            with pytest.raises(ValueError):
                p.status({**record,k:v},case,study)
        p.status({**record,"in_time":False,"elapsed_ns":90_000_000_001},case,study)


def test_invalid_input_and_disrupted_case_do_not_acquire_credit():
    assert len(set(tuple(case.values()) for case in study.cases()))==16
    case=next(study.cases())
    g,ref,basis=toy()
    invalid=p.timed(study,g,ref,basis[:-1],case)
    assert invalid["error"] and "result" not in invalid and not invalid["in_time"]
    p.status(invalid,case,study)
    with pytest.raises(ValueError):
        p.status({**invalid,"receipt":"0"*64},case,study)
    p.status(dict(case=case,**p.UNSCORED,error="interrupted",in_time=False),case,study)
