from copy import deepcopy

import pytest
from .protocol import (PROOFS, at_least, freeze, group_counts, scenarios, school_gate, score,
                       seal, verified_scope)


def sample():
    return {"school_id":"sample","term":"t","scenario_id":"normal","evidence_type":"synthetic",
            "population":{"enrolled_count":4},
            "students":[{"id":"a","requests":[{"id":"r","courses":["A"]}]},
                        {"id":"a","requests":[{"id":"r","courses":["A"]}]},
                        {"id":"b","requests":[],"min_credits":0,"no_demand_reason":"leave"},
                        {"id":"c","requests":[]},{"id":"d","incomplete":True}]}


def test_freeze_before_solving(tmp_path):
    d = sample()
    m = seal(d, tmp_path / "unit.json")
    assert m["N"] == 3 and m["duplicates"] == ["a"] and m["zero_demand"] == {"b":"leave"}
    assert seal(d, tmp_path / "unit.json") == m
    d["students"].pop()
    with pytest.raises(ValueError, match="sealed"):
        seal(d, tmp_path / "unit.json")
    d = sample()
    d["students"][1]["year"]=2
    with pytest.raises(ValueError, match="Conflicting"):
        freeze(d)
    d = sample()
    d["students"][2]["min_credits"]=3
    with pytest.raises(ValueError, match="exclusion"):
        freeze(d)


def verdict(k,n,**extra):
    return score(k,n,**dict(dict(hard=0, valid=True, candidate_s=1, limit_s=2, within_memory=True,
                                 full_evidence=True),**extra))


def test_strict_thresholds_and_budget():
    assert verdict(95,100)["pass_95"] is True
    assert verdict(9499,10000)["pass_95"] is False
    assert verdict(95,100,hard=1)["pass_95"] is False
    assert verdict(100,100,valid=False)["pass_95"] is False
    assert verdict(100,100,candidate_s=None)["pass_95"] is False
    assert verdict(100,100,candidate_s=2.0001)["pass_95"] is False
    assert verdict(100,100,candidate_s=2)["pass_95"] is True
    assert verdict(100,100,within_memory=False)["pass_95"] is False
    assert verdict(100,100,recovery_ok=False)["pass_95"] is False
    assert verdict(0,0)["pass_95"] is None
    assert verdict(99,100,full_evidence=False)["pass_95"] is None
    assert verdict(99,100,required=False)["pass_95"] is None
    with pytest.raises(ValueError):at_least(101,100)


def test_missing_source_never_certifies_real_scope():
    d=sample()
    d["evidence_type"]="real_full"
    d["population"]["confirmed"]=True
    d["confirmation"]={"holdout":True,"not_used_for_tuning":True,"independent_review":True,
                       "registration_ref":"fixture","sources":{k:"test" for k in PROOFS}}
    assert verified_scope(d,freeze(d))
    del d["confirmation"]["sources"]["faculty"]
    assert not verified_scope(d,freeze(d))


def test_hidden_major_and_double_count():
    students = {str(i):{"majors":["small","shared"] if i<100 else ["shared"],
                        "year":"5" if i<100 else "transfer","disciplines":["design"],
                        "campus":"central"} for i in range(10000)}
    audit = {k:{"complete":int(k)>=100,"reasons":["lab_closed"]} for k in students}
    groups = group_counts(students,audit,[str(i) for i in range(100)])
    def pick(axis, label):
        return next(g for g in groups if g["axis"]==axis and g["labels"]==label)
    assert pick("major",["shared"])["rate"]==.99
    assert pick("major",["small"])["K"]==0
    assert pick("major_year",["small","5"])["reasons"]=={"lab_closed":100}
    assert pick("affected",["direct"])["threshold_met"] is False
    assert len(students)==10000 and groups[0]["rate"]==0
    with pytest.raises(ValueError):group_counts(students,{})


def test_all_required_units_in_one_vintage():
    rows=[dict(school_id="S",term="T",run_id="R",scenario_id=x,evidence_type="real_full",
               pass_95=True,K=95,N=100,hard_violations=0) for x in scenarios()]
    gate=lambda items:school_gate(items,"S","T","R")["pass_95"]
    assert gate(rows) is True
    assert gate(rows[1:]) is None
    rows[0]["K"]=94
    alternative=deepcopy(rows[0])
    alternative.update(K=100,run_id="other")
    assert gate([*rows,alternative]) is False
    with pytest.raises(ValueError):gate([*rows,rows[0]])
