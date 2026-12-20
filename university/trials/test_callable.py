"""Independent capacity tests, paired calendars, exhaustive short call schedules."""
from copy import deepcopy
from itertools import product
from math import ceil

import pytest

from ..campus.audit import audit
from ..campus.protocol import SPEC,digest
from ..campus.schema import Invalid
from .callable import (TRACKS,authorize_rooms,certify_idle,charge,check_authority,dispatch,
                       mask_table,minimize_idle,room_bound,sections,track)
from .callup import source
from .intake import context
from .standby import templates


@pytest.mark.parametrize("key,need,possible",[
    ("harvard.edu",7,6),("mit.edu",6,7)
])
def test_dated_conflict_certificate_for_holdback_and_actual_mix(key,need,possible):
    g,m,old,prior,full,a=source(key)
    arrivals=context(key)[-1]["demand_surge.heavy"]["new_students"]
    b=room_bound(g)
    assert b["excluded"] and b["max_lectures"]==6 and b["min_lectures"]==8
    assert all(len(r["overlaps"])==1 and r["limit"]==3 for r in b["rooms"].values())
    actual=room_bound(g,arrivals)
    assert actual["min_lectures"]==need and actual["new_upper"]==possible
    assert actual["excluded"]==(possible<7)
    assert room_bound(g,arrivals[::-1])==actual
    other=authorize_rooms(g)
    check_authority(g,other)
    assert not room_bound(other)["excluded"]
    assert other["rooms"]==g["rooms"] and other["teachers"]==g["teachers"]
    q=deepcopy(other)
    next(s for s in q["sections"] if s["id"]=="ST-L2")["options"][-1]["capacity"]+=1
    with pytest.raises(Invalid):
        check_authority(g,q)
    q=deepcopy(other)
    q["rooms"][0]["capacity"]+=1
    with pytest.raises(Invalid):
        check_authority(g,q)


@pytest.fixture(scope="module")
def archived():
    key="caltech.edu"
    g,m,old,parent,full,b=source(key)
    tickets=parent["record"]["log"]["tickets"]
    decision=minimize_idle(g,old,full,tickets)
    cold,a=certify_idle(g,old,full,tickets,decision)
    return g,old,full,tickets,decision,cold


def test_dynamic_states_equal_every_ordered_product(archived):
    g,old,full,tickets,decision,cold=archived
    ids=decision["eligible"]
    masks=mask_table(tickets,ids)
    assert len(tickets)==7 and masks[0]=={0}
    bits={k:2**i for i,k in enumerate(ids)}
    for n in (1,2,4,7):
        combos=set()
        for x in product(TRACKS,repeat=n):
            used=set().union(*(sections(tickets[i][k]) for i,k in enumerate(x)))
            combos.add(sum(bits.get(s,0) for s in used))
        assert masks[n]==combos
    assert sum(charge(g,full).values())-sum(charge(g,cold).values())==decision["minutes"]>0


def test_activations_are_sufficient_and_necessary(archived):
    g,old,full,tickets,decision,cold=archived
    profiles=templates(g)
    for level,meta in SPEC["levels"].items():
        n=ceil(len(g["students"])*meta["new_share"])
        for x in [TRACKS[i:i+1]*n for i in range(4)]+[(TRACKS*2)[:n]]:
            live=deepcopy(g)
            p=[dict(profiles[k],id=f"arrival-{j}") for j,k in enumerate(x)]
            live["students"].extend(p)
            live["population"]["enrolled_count"]+=n
            new=dispatch(cold,full,p,tickets,live)
            opened=set(new["open"])-set(cold["open"])
            assert opened==set().union(*(sections(new["assignments"][person["id"]]) for person in p))-set(cold["open"])
            assert len(opened)<=decision["budgets"][level]["maximum"]
            a=audit(live,new)
            assert a["valid"] and a["K"]==a["N"]
            for sid in opened:
                damaged=deepcopy(new)
                damaged["open"].pop(sid)
                assert not audit(live,damaged)["valid"]


def test_activation_tamper(archived):
    g,old,full,tickets,decision,cold=archived
    initial=digest(full)
    for field in ("minutes","idle","limit"):
        bad=deepcopy(decision)
        if field=="minutes":
            bad["minutes"]+=1
        if field=="idle":
            bad["idle"].append("Core-A")
        if field=="limit":
            bad["budgets"]["light"]["limit"]+=1
        with pytest.raises(Invalid):
            certify_idle(g,old,full,tickets,bad)
    assert digest(full)==initial and all(s not in cold["open"] for s in decision["idle"])
