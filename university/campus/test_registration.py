"""All-or-none requests and many-to-many section combinations on one physical ledger."""
from copy import deepcopy
from itertools import product
from random import Random
import pytest

from .audit import audit
from .choices import Instance
from .diagnostics import seat_cuts
from .fixtures import registration_demo, concentration
from .schema import validate, Invalid
from .solver import solve
from ..exchange.workbook import export_xlsx, load_input


def verified(doc,mode="coverage"):
    answer=solve(doc,mode=mode)
    assert answer["status"]=="OPTIMAL"
    a=audit(doc,answer["plan"])
    assert a["valid"]
    return a,answer["plan"]


@pytest.mark.parametrize("mode",["published","coverage","balanced","physical","decomposed"])
def test_no_substituting_the_other_section_even_when_it_has_spare_seats(mode):
    d=registration_demo()
    a,p=verified(d,mode)
    assert a["K"]==12 and a["N"]==14
    assert {k:v["assigned"] for k,v in a["occupancy"].items() if k in ("A1","A2","B1")}=={
        "A1":10,"A2":2,"B1":12}
    assert all(v["credits"]==(7 if uid.startswith("Green") else 6) if v["complete"] else
               v["assigned"]==0 for uid,v in a["outcomes"].items())
    cuts=seat_cuts(d)
    assert cuts["K_upper"]==12 and cuts["additional_seats_lower_bound"]==2
    assert cuts["cuts"][0]["registration_cut"]==[{"sections":["A1"],"people":12}]
    assert cuts["cuts"][1]["authorized_capacity_upper"]==14
    assert load_input(export_xlsx(d))==d


def test_raw_export_detects_tuple_wrong_tags_wrong_alias_and_split_block():
    d=registration_demo()
    a,plan=verified(d)
    uid=next(i for i in plan["assignments"] if i.startswith("Blue") and a["outcomes"][i]["complete"])
    for seats,raw,error in [(["A1"],"X","unapproved_registration_set"),
                            (["A1","D1"],"X","registration_set_eligibility"),
                            (["D2","A1"],"A","registration_set_eligibility"),
                            (["A2","D2"],"X","unapproved_registration_set")]:
        new=deepcopy(d)
        student=next(p for p in new["students"] if p["id"]==uid)
        student["requests"][0]["courses"]=["A","X"]
        from .protocol import digest
        altered=deepcopy(plan)
        altered["input_hash"]=digest(new)
        altered["assignments"][uid]["R1"]=[{"course":raw,"sections":seats}]
        verdict=audit(new,altered)
        assert not verdict["valid"] and error in {r["code"] for r in verdict["errors"]}
    ref=deepcopy(plan)
    ref["assignments"][uid]["R1"][0]["sections"].reverse()
    assert audit(d,ref)["valid"]
    del ref["assignments"][uid]["R1"]
    assert "split_registration_group" in {x["code"] for x in audit(d,ref)["errors"]}


def test_all_or_none_crossing_blocks_and_full_request_quantity():
    d=concentration(1)
    p=d["students"][0]
    p["atomic_requests"]=[dict(id="x",requests=["R2","R1"],source="paired"),
                          dict(id="y",requests=["R2","R3"],source="paired")]
    assert {len(r.allocation) for r in Instance(d).routes(p["id"])}=={0,3}
    d["sections"][1].update(cancelled=True,required=False)
    a,t=verified(d)
    assert a["K"]==0 and t["assignments"][p["id"]]=={}
    p["requests"]=[dict(id="R1",courses=["A","B"],count=2),dict(id="R2",courses=["C"])]
    p["atomic_requests"]=p["atomic_requests"][:1]
    assert [r.allocation for r in Instance(d).routes(p["id"])]==[{}]


def test_unlisted_approvals_do_not_become_cartesian_or_earn_default_credits():
    d=registration_demo()
    d["courses"][0]["registration_sets"]=[]
    a,p=verified(d,"physical")
    assert seat_cuts(d)["K_upper"]==a["K"]==0
    assert all(not items for items in p["assignments"].values())
    d=registration_demo()
    d["students"][-1].update(min_credits=6,max_credits=6)
    d["students"][-2]["tags"].append("NoPermit")
    a,p=verified(d)
    assert a["K"]==10 and not p["assignments"]["Green1"]
    d["students"][-1]["protected"]=True
    assert solve(d)["status"]=="INFEASIBLE"


def test_invalid_rule_shape_and_cross_course_component_rejected():
    for change in (dict(sections=["A1","A2"]),dict(sections=["A1","B1"]),
                   dict(sections=["D1"]),dict(sections=["A2"]),dict(sections=["A1","D1","D1"]),
                   dict(source=""),dict(any_tags=[]),dict(allowed_courses=["B"]),dict(credits=True),
                   {"tags":["wrong-key"]}):
        d=registration_demo()
        d["courses"][0]["registration_sets"][0].update(change)
        with pytest.raises(Invalid):
            validate(d)
    for key in ("registration_sets","additional_components"):
        d=registration_demo()
        del d["courses"][0][key]
        with pytest.raises(Invalid):
            validate(d)
    d=registration_demo()
    d["students"][0]["atomic_requests"][0]["requests"].append("R100")
    with pytest.raises(Invalid):
        validate(d)


def test_cut_certificate_over_random_authorized_combinations_vs_exhaustive():
    rng=Random(351)
    for _ in range(24):
        d=registration_demo()
        d["students"]=[d["students"][i] for i in (0,1,6,7,12,13)]
        d["population"]["enrolled_count"]=6
        d["courses"][0]["registration_sets"][1].pop("allowed_courses")
        for rule in d["courses"][0]["registration_sets"]:
            rule["any_tags"]=rng.sample(["Red","Blue","Green"],rng.randint(1,3))
            rule["credits"]=3
        for p in d["students"]:
            p.update(min_credits=6,max_credits=6)
        for section in d["sections"]:
            if section["id"]!="B1":
                section["options"][0]["capacity"]=rng.randint(1,5)
        cap={s["id"]:s["options"][0]["capacity"] for s in d["sections"]}
        pools=[]
        for p in d["students"]:
            pools.append([[]]+[r["sections"] for r in d["courses"][0]["registration_sets"]
                               if set(r["any_tags"]).intersection(p["tags"])])
        brute=max(sum(bool(x) for x in selected) for selected in product(*pools)
                  if all(sum(sec in x for x in selected)<=limit for sec,limit in cap.items()))
        assert seat_cuts(d)["K_upper"]>=brute
        assert verified(d,"physical")[0]["K"]==brute

def test_added_and_rebalanced_seats_are_separate_scenarios():
    from .fixtures import registration_budget
    base=registration_demo()
    for doc,expected,opened in [(registration_budget(1),13,15),(registration_budget(2),14,16),
                                (registration_budget(redistribute=True),14,14)]:
        assert all(doc[k]==base[k] for k in ("students","rooms","teachers","patterns","courses"))
        assert verified(doc,"published")[0]["K"]==12
        for mode in ("coverage","balanced","physical"):
            a,plan=verified(doc,mode)
            assert a["K"]==seat_cuts(doc)["K_upper"]==expected
            assert a["seat_pools"]["combined"]["offered"]==opened
            if opened==14:
                assert plan["open"]["A1"]=="raise-2" and plan["open"]["A2"]=="lower-2"
                plan["open"]["A2"]="class"
                errors=audit(doc,plan)["errors"]
                assert [x["code"] for x in errors]==["shared_offered_limit"]
            else:
                assert a["seat_expansion"]["activated"]==opened-14


def test_offered_ledger_includes_occupied_and_outside_once():
    from .fixtures import registration_budget
    d=registration_budget(redistribute=True)
    pool=d["seat_pools"][0]
    pool.update(outside=1,max_offered=15,capacity=15)
    d["sections"][0].update(occupied=1)
    a,t=verified(d)
    assert a["K"]==13
    assert a["seat_pools"]["combined"]==dict(assigned=13,external=2,capacity=15,offered=15,max_offered=15)
    pool.update(max_offered=True)
    with pytest.raises(Invalid):
        validate(d)
