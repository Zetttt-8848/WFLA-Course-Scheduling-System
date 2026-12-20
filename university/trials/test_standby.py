"""Standby guarantees hold for every small mixture, not only pure worlds."""
from copy import deepcopy
from itertools import product

import pytest

from ..campus.audit import audit
from ..campus.disrupt import design,impact
from ..campus.protocol import freeze
from ..campus.schema import Invalid
from ..campus.solver import solve
from ..campus.witness import replay
from .profile import generate
from .reserve import normal,incident,respond
from .standby import (TRACKS,activate,certify,check_menu,fits,lower_bound,redesign,
                      templates)


def toy(size=3):
    d=generate("mit.edu")
    d["school_id"]="trial-toy.example"
    d["students"]=[s for s in d["students"] if int(s["id"][-3:])<size]
    d["population"]["enrolled_count"]=len(d["students"])
    d["provenance"]["cohort_size"]=size
    for s in d["sections"]:
        for o in s["options"]:
            o["capacity"]=(size+1 if s["course"] in TRACKS else 4*size+2 if s["id"]=="Core-A"
                           else 8 if s["id"]=="Core-B" else 2*size+4)
    d["patterns"]={f"P{k}":[dict(days="MW",start=f"{8+2*k:02d}:00",end=f"{9+2*k:02d}:00")] for k in range(8)}
    return d


@pytest.fixture(scope="module")
def advanced():
    d=toy()
    p=solve(d,mode="physical")["plan"]
    assert audit(d,p)["K"]==12
    g=redesign(d,"standby")
    check_menu(d,g,"standby")
    f=freeze(g,variant="transfer")
    r=normal(g,f,p)
    future=r["record"]["log"]["tickets"]
    plan,a=replay(g,f,r["record"])
    return d,p,g,f,r,future,plan,a


def test_all_mixtures_standby_and_counted_cost(advanced):
    _,p,g,_,r,future,plan,a=advanced
    t=r["trace"]
    assert t==certify(g,p,plan,future)
    assert t["certified"]==t["H"]==2
    assert t["lower_classes"]==t["lower_seats"]==t["new_sections"]==t["new_component_seats"]==8
    assert t["extra_teaching_minutes"]>0 and a["N"]==a["K"]==12
    profiles=templates(g)
    for size in range(len(future)+1):
        for buckets in product(TRACKS,repeat=size):
            people=[dict(profiles[k],id=f"arrival-{j}") for j,k in enumerate(buckets)]
            assert fits(g,people,future)
            live=deepcopy(g)
            live["students"].extend(people)
            live["population"]["enrolled_count"]+=size
            new=activate(plan,people,future,live)
            b=audit(live,new)
            assert b["valid"] and b["N"]==b["K"]==12+size
            assert new["open"]==plan["open"]
            assert all(new["assignments"][u]==v for u,v in plan["assignments"].items())


def test_reject_corruption_and_unsupported_profiles(advanced):
    d,p,g,_,_,future,plan,_=advanced
    mixed=deepcopy(future)
    mixed[0]["Track1"]["R1"][0]["sections"][0]="bogus"
    with pytest.raises(Invalid,match="shared seats"):
        certify(g,p,plan,mixed)
    broken=deepcopy(future)
    broken[0]["Track1"]["R2"][0]["sections"].pop()
    with pytest.raises(Invalid,match="infeasible"):
        certify(g,p,plan,broken)
    arrival=templates(g)["Track0"]
    assert not fits(g,[arrival]*3,future)
    changed=dict(arrival,max_credits=0)
    assert not fits(g,[changed],future)
    for field in ("room","option","eligibility"):
        z=deepcopy(g)
        if field=="room":
            z["rooms"][0]["capacity"]+=1
        if field=="option":
            z["sections"][-1]["options"][0]["capacity"]+=1
        if field=="eligibility":
            z["sections"][-1]["requires_tags"]=["priority"]
        with pytest.raises(Invalid):
            check_menu(d,z,"standby")


@pytest.mark.parametrize("with_tickets",[True,False])
def test_direct_dispatch_or_one_global_recovery(advanced,with_tickets):
    d,p,g,f,_,future,plan,_=advanced
    seal,e=incident(g,plan,p,f["variant"],design(d,p,"demand_surge","heavy"))
    x=impact(g,plan,e)
    live=x["changed"]
    b=respond(g,plan,future if with_tickets else [],e,f["variant"],seal["max_edits"])
    w=b["record"]
    assert b["elapsed"]>=w["log"]["runtime_s"]+w["audit_s"]
    assert w["log"]["seconds"]<=20
    assert w["log"]["mode"]==("assign_slots" if with_tickets else "physical")
    new,a=replay(live,freeze(live,variant=f["variant"]),w)
    assert a["K"]==a["N"]==14 and a["valid"] and w["summary"]["pass_95"] is None
    if with_tickets:
        assert plan["open"]==new["open"]


def test_restricted_elective_overflow_and_original_floor():
    d=generate("upenn.edu")
    g=redesign(d,"standby")
    check_menu(d,g,"standby")
    pool=g["seat_pools"][-1]
    assert pool["max_open"]==1 and pool["capacity"]==2
    assert lower_bound(d)==lower_bound(g)
    assert lower_bound(g)["seats"]==9*8+2*2
    assert len(d["sections"])==len(redesign(d,"rotations")["sections"])
    del pool["max_open"]
    with pytest.raises(Invalid):
        check_menu(d,g,"standby")
