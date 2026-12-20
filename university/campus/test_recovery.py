from copy import deepcopy
import pytest
from .fixtures import (capacity_demo, joint_demo, hidden_group, cross_listed, building, option,
                       slot, staff, course,section,person)
from .protocol import digest,at_least
from .audit import audit
from .runner import execute
from .disrupt import design,impact,apply
from .horizon import verify_history,remaining_term
from .recovery import repair,rollback
from .schema import Invalid


def base(doc):
    b=execute(doc,mode="published")
    assert b["audit"]["valid"]
    return b["solver"]["plan"]


def test_thirty_recovered_but_disruption_budget_fails():
    doc=cross_listed()
    doc["sections"][1]["required"]=False
    doc["rooms"].append(building("reserve",34,features=["lab"]))
    doc["sections"][1]["options"].append(option("other","T1","reserve","U",34))
    plan=base(doc)
    shock=design(doc,plan,"lab_closure")
    out=repair(doc,plan,shock)
    none=out["methods"]["none"]
    assert none["summary"]["K"]==0
    assert none["audit"]["valid"] and "L1" not in none["solver"]["plan"]["open"]
    for name in ("local","global"):
        method=out["methods"][name]
        delta=method["change"]
        assert delta["affected"]==delta["recovered"]==30
        assert delta["newly_unserved"]==0
        assert not delta["within_change_limit"] and not delta["recovery_ok"]
        assert method["solver"]["plan"]["open"]["L1"]=="other"
    with pytest.raises(Invalid):
        rollback(doc,plan,out["rollback"],restored=False)
    with pytest.raises(Invalid):
        rollback(out["changed"],plan,out["rollback"],restored=True)
    assert rollback(doc,plan,out["rollback"],restored=True)==plan


def test_surge_frozen_before_decisions():
    d=capacity_demo(100)
    p=base(d)
    event=design(d,p,"demand_surge","heavy")
    r=repair(d,p,event)
    assert r["manifest"]["N"]==r["manifest"]["enrolled_count"]==110
    for method in r["methods"].values():
        assert method["summary"]["K"]==100
        delta=method["change"]
        assert delta["new_K"]==0 and delta["new_N"]==10
        assert delta["newly_unserved"]==0 and delta["incumbent_K"]==100
        assert delta["recovery_rate"] is None and not delta["combined_threshold"]
    event["new_students"][0]["id"]=d["students"][0]["id"]
    with pytest.raises(Invalid):
        apply(d,p,event)


def test_unrepairable_lock_does_not_disappear():
    d=capacity_demo(10,10)
    p=base(d)
    event=design(d,p,"section_cancelled","medium")
    r=repair(d,p,event)
    for b in r["methods"].values():
        assert b["solver"]["plan"] is None and b["change"]["recovered"] is None
        assert b["summary"]["K"] is None
        assert not b["change"]["recovery_ok"]


def test_midterm_history_is_immutable_and_blocks_late_enrollment():
    d=capacity_demo(5,5)
    d["teachers"].append(staff("backup",["A"]))
    d["sections"][0]["options"].append(option("new","M1","R","backup",5))
    p=base(d)
    e=design(d,p,"instructor_absence",cutoff="2026-09-10")
    r=repair(d,p,e)
    projected=r["changed"]
    assert verify_history(d,p,e,projected)
    assert projected["history"]["delivered"]["A1"]["meetings"][0][0]=="2026-09-07"
    assert projected["history"]["teacher_usage"]["T"]["minutes"]==60
    for name in ("local","global"):
        a=r["methods"][name]["audit"]
        assert a["K"]==5 and a["taught"]=={"T":[],"backup":["A1"]}
        assert [z[0] for z in a["events"]["A1"]]==["2026-09-14"]
    fake=deepcopy(projected)
    fake["history"]["teacher_usage"]["T"]["minutes"]=0
    with pytest.raises(Invalid):
        verify_history(d,p,e,fake)
    e=design(d,p,"demand_surge",cutoff="2026-09-10")
    e["new_students"][0]["continued_sections"]=["A1"]
    with pytest.raises(Invalid):
        apply(d,p,e)
    del e["new_students"][0]["continued_sections"]
    after=apply(d,p,e)
    candidate=execute(after)["solver"]["plan"]
    newcomer=e["new_students"][0]["id"]
    assert candidate["assignments"][newcomer]=={}
    candidate["assignments"][newcomer]=candidate["assignments"]["S00000"]
    candidate["assignments"]["S00000"]={}
    assert "retroactive_enrollment" in {x["code"] for x in audit(after,candidate)["errors"]}


def test_completed_section_frozen_and_weekly_contract_carried_over():
    d=joint_demo(1)
    d["patterns"]["M1"]=[slot("M","09:00","10:00",last="2026-09-07")]
    d["patterns"]["M2"]=[slot("W","09:00","10:00",last="2026-09-09")]
    d["teachers"][0].update(max_weekly=60,max_minutes=120)
    d["sections"][1]["options"].append(option("takeover","M2","L","T",1))
    p=base(d)
    e=design(d,p,"instructor_absence",cutoff="2026-09-08")
    assert e["teachers"]==["U"]
    result=repair(d,p,e,strategies=["global"])
    assert result["changed"]["sections"][0]["history_finished"]
    assert result["methods"]["global"]["solver"]["status"]=="INFEASIBLE"
    d["teachers"][0]["max_weekly"]=120
    p=base(d)
    e=design(d,p,"instructor_absence",cutoff="2026-09-08")
    b=repair(d,p,e,strategies=["global"])["methods"]["global"]
    assert b["audit"]["K"]==1 and b["solver"]["plan"]["open"]["A1"]=="fixed"
    e["sections"]=["A1"]
    with pytest.raises(Invalid):
        apply(d,p,e)


def test_travel_quarantine_removes_only_the_conflicting_student_choice():
    d=joint_demo(1)
    d["rooms"][1]=building("L",2,"Harbor","Far")
    d["sections"][1]["options"][-1]["capacity"]=2
    d["travel"]={"Centre":{"Harbor":10}}
    d["patterns"]["M2"]=[slot("M","10:15","11:15")]
    d["students"].append(person("other",["B"]))
    d["population"]["enrolled_count"]=2
    p=base(d)
    e=design(d,p,"travel_delay")
    r=repair(d,p,e)
    assert r["impact"]["affected"]==["S00000"]
    assert r["methods"]["none"]["audit"]["outcomes"]["other"]["complete"]
    assert r["methods"]["none"]["summary"]["K"]==1


def test_large_group_failure_is_visible_even_at_99_percent():
    """Default CI checks the full 10,000-person ledger with independent audited assignments."""
    d=hidden_group()
    p=dict(input_hash=digest(d),open=d["published"],assignments={})
    for i,student in enumerate(d["students"]):
        p["assignments"][student["id"]]={"R1":[dict(course="B" if i>=9900 else "A",sections=[f"S{i//100}"])]}
    assert audit(d,p)["K"]==10000
    e=design(d,p,"lab_closure")
    e["rooms"]=["LAB"]
    reference=impact(d,p,e)
    out=reference["diagnostic"]
    failed=next(g for g in out["groups"] if g["axis"]=="major" and g["labels"]==["Lab"])
    assert out["N"]==10000 and out["K"]==9900 and at_least(out["K"],out["N"])
    assert (failed["K"],failed["N"])==(0,100)
    assert len(reference["affected"])==100
    result=repair(d,p,e,strategies=["local"])["methods"]["local"]
    assert result["summary"]["K"]==10000
    assert result["change"]["recovered"]==100 and result["change"]["changed_sections"]==1
    assert result["change"]["newly_unserved"]==0
