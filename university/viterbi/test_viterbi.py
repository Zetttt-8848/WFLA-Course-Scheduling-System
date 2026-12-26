"""Structural tests and a disjoint two-student integration fixture, never a study case."""
from copy import deepcopy
from collections import Counter

import pytest

from ..campus.protocol import freeze
from .grid import DESIGN,cases
from .data import evidence,build,alternatives,minute
from .clocks import contact,proof,standard
from .checks import bound,resources,evaluate
from .run import candidate,identity


def test_cross_check_independent_domains():
    _,rows,groups,profile=evidence()
    assert len(rows)==29
    assert sum(len(ds) for x in groups.values() for ds in x.values())==16
    for k,row in rows.items():
        domain=alternatives(row,profile)
        assert {minute(t) for d,t,b in domain}==set(standard(row))
        assert all(d==row["days"] and minute(b)-minute(t)==minute(row["end"])-minute(row["start"])
                   for d,t,b in domain)


def test_clock_envelope_and_contact_are_not_a_compliance_verdict():
    assert [(r["assignments"],r["pairs"],r["minimum"],r["printed_minimum"]) for r in proof()]==[
        (20000,80,1,1),(20000,80,1,1),(20000,80,None,None)]
    assert sum(proof()[-1]["feasible"])==0
    assert all(x["feasible"][0]==0 for x in proof())
    assert Counter(x["total"] for x in contact())==Counter({2970:1,4900:1,4010:1,2650:6,2750:10})
    assert sum(x["determination"]=="unresolved" for x in contact())==17


def test_frozen_denominators_and_bounds():
    sample=list(cases())
    assert len({c["scenario_id"] for c in sample})==len(sample)==30
    for c in sample:
        a=bound(c,"published")
        b=bound(c,"flow")
        assert a["ise_upper"]==0
        assert b["other"]==(164 if c["background"]=="shared" else 0)
        assert b["need_ise"]==(c["cohort"]*95+99)//100
        assert b["ise_upper"]==(0 if c["gap"]==15 else min(c["cohort"],36 if b["other"] else 40))
    d=build(sample[-1])
    assert len(d["students"])==207 and sum(p.get("protected",False) for p in d["students"])==164
    assert len(d["rooms"])==len(d["teachers"])==8
    assert identity(sample[-1],d)["case"]["N"]==207


def test_separate_two_person_fixture_and_resource_tamper():
    c=dict(cohort=2,N=2,gap=10,background="none",scenario_id="unit-check")
    d=build(c)
    m=freeze(d)
    prior=None
    for mode in DESIGN["methods"]:
        result=candidate(d,m,mode,prior)
        assert result["summary"]["pass_95"] is None
        assert result["summary"]["hard_violations"]==0
        plan=result["solver"]["plan"]
        scores,prior=evaluate(c,d,mode,plan,result["audit"],prior)
        assert scores["ise"]==(0 if mode=="published" else 2)
        if mode=="flow":
            assert len(scores["edits"])==1
        bad=deepcopy(result["audit"])
        bad["events"]["31683"].pop()
        with pytest.raises(ValueError,match="Source date"):
            resources(d,plan,bad)
