"""Protect projected demand, approvals, transfer, room and source identities."""
from collections import Counter
from copy import deepcopy
import pytest

from .instance import build, pairs, inputs
from .bounds import ceiling
from ..campus.protocol import digest, freeze
from ..campus.audit import audit
from ..campus.fixtures import joint_demo


def test_scope_configuration_identity_and_missing_resources():
    d=build()
    assert freeze(d)["N"]==1320 and d["population"]["enrolled_count"] is None
    assert all(p["majors"]==[] and p["disciplines"]==[] and p["year"]=="1" for p in d["students"])
    assert (len(d["courses"]),len(d["sections"]),len(d["fig"]["registrations"]))==(115,248,186)
    assert len(d["fig"]["blocked"])==27
    assert sum(bool(r["optional_discussion"]) for r in d["fig"]["registrations"])==1
    assert len(d["teachers"])==129 and len(d["published"])==221
    rooms={r["id"]:r for r in d["rooms"]}
    evidence={r["room_id"]:r for r in inputs()[1]}
    for sid,r in rooms.items():
        assert evidence[sid]["service"]=="In Service" and evidence[sid]["capacity"]==r["capacity"]
        assert sid not in ("grainger | 2080","morgridge | b2550")
    for s,c in zip(d["sections"],d["fig"]["components"],strict=True):
        if c["kind"]=="LAB" or c["original"]["status"]!="timed":
            assert s["id"] in d["fig"]["blocked"] and s["options"]==[]
        for o in s["options"]:
            assert o["capacity"]==sum(s["reserves"].values())<=rooms[o["room"]]["capacity"]
            if o["room"].startswith("morgridge | 2"):
                assert all(m["end"]<="17:30" for m in d["patterns"][o["pattern"]])
    assert (len(pairs(d)),sum(q[3] for q in pairs(d)))==(164,3360)
    t=build("overflow")
    assert len(t["students"])==1650 and len(pairs(t))==164
    for k in ("rooms","sections","patterns","teachers","travel","courses","seat_pools"):
        assert d[k]==t[k]
    with pytest.raises(ValueError,match="Unregistered"):
        build(dict(d["fig"]["case"],each=10))


def test_all_alternatives_and_compulsory_credits():
    d=build("option-requests")
    assert sum(len(p["requests"]) for p in d["students"])==186*20
    assert len(d["seat_pools"])==1 and len(d["seat_pools"][0]["sections"])==4
    assert len({r["class_number"] for r in d["fig"]["registrations"]
                if r["course"]=="Pharmacy 125"})>=2
    for p in d["students"][::20]:
        assert p["atomic_requests"][0]["requests"]==[q["id"] for q in p["requests"]]
        assert p["min_credits"]==p["max_credits"]
    assert len(pairs(d))>=164


def test_conditional_upper_bound_fails_closed():
    d=build("overflow")
    rows=ceiling(d,"coverage")
    assert len(rows)==66 and all(q["upper"]<=20 for q in rows)
    assert all(q["cap_witness"] for q in rows)
    assert {q["fig"] for q in rows if q["missing"]} and all(q["N"]==25 for q in rows)
    d["sections"][0]["options"][0]["capacity"]+=1
    with pytest.raises(ValueError,match="Unrestricted"):
        ceiling(d,"coverage")


def test_single_side_registration_defect_is_not_partial_credit():
    # Boston College incident pattern, synthetic times, counts and resources.
    d=joint_demo(1)
    p=d["students"][0]
    p["atomic_requests"]=[dict(id="CP-EQ",requests=["R1","R2"],source="pair-regression")]
    valid=dict(input_hash=digest(d),open=d["published"],assignments={p["id"]:{
        "R1":[dict(course="A",sections=["A1"])],"R2":[dict(course="B",sections=["B1"])]}})
    assert audit(d,valid)["K"]==1
    for rid in ("R1","R2"):
        bad=deepcopy(valid)
        del bad["assignments"][p["id"]][rid]
        out=audit(d,bad)
        assert out["K"]==0 and "split_registration_group" in {e["code"] for e in out["errors"]}

def test_compact_assignments_cover_every_member_exactly_once():
    from .experiments import pack,unpack
    d=joint_demo(3)
    a={p["id"]:{} for p in d["students"]}
    plan=dict(input_hash=digest(d),open=d["published"],assignments=a)
    encoded=pack(d,plan)
    assert encoded["runs"]==[[3,{}]] and unpack(d,encoded)==plan
    encoded["runs"][0][0]-=1
    with pytest.raises(ValueError,match="Omitted"):
        unpack(d,encoded)
    encoded["runs"][0][0]=3
    encoded["runs"][0][1]={"R1":[]}
    with pytest.raises(ValueError,match="integrity"):
        unpack(d,encoded)
