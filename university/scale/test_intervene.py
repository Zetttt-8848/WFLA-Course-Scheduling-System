"""Test invariants on an already published reference and on a tiny independent example."""
from copy import deepcopy
import pytest
from .audit import audit,limits
from .intervene import reference,adapt,solve,decode
from .model import resources
from ..campus.protocol import digest


def test_alternate_budgets_cannot_change_requests_or_original_ledger():
    for arm in ("one_short","room_floor","delay","combined"):
        ref=reference("caltech.edu",arm)
        old=ref["input"]
        original=digest(old)
        d=adapt(old,arm)
        c=d["counterfactual"]
        assert digest(old)==original
        assert d["staff"]==old["staff"] and d["students"]==old["students"]
        assert d["travel"]==old["travel"] and d["pools"]==old["pools"]
        for k,v in old["rooms"].items():
            assert d["rooms"][k]==v
        assert len(d["rooms"])==len(old["rooms"])+c["added_rooms"]
        assert limits(d)["below_95_proved_by_rooms"]==(arm=="one_short")
        for s,t in d["slots"].items():
            delta=c["delay"] if s in ("C","D") else 0
            assert t==[old["slots"][s][0],*[v+delta for v in old["slots"][s][1:]]]


def test_small_protected_flows_round_trip():
    d=deepcopy(reference("caltech.edu","delay")["input"])
    d["students"]=d["students"][:6]
    for p in d["students"]:
        p.update(band=0,ready=True,blocked=None,alternate=True)
    d.update(resources(len(d["students"]),"normal"))
    prior=[[1]]+[[] for _ in range(5)]
    c,log=solve(d,prior)
    p=decode(d,prior,c)
    assert p["assignments"][0] and audit(d,p)["K"]==log["K"]==6
    assert decode(d,prior,c)==p
    bad=deepcopy(c)
    bad["routes"][0]=[0]*len(bad["routes"][0])
    with pytest.raises(ValueError):
        decode(d,prior,bad)
    bad=deepcopy(c)
    bad["routes"].append([])
    with pytest.raises(ValueError):
        decode(d,prior,bad)
