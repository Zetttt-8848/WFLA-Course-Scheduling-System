from copy import deepcopy
import pytest
from .fixtures import capacity_demo,option,section,building,staff
from .runner import execute
from .readiness import check_packages
from .schema import Invalid


def test_spare_packages_never_increase_k_or_fulfill_minimum():
    d=capacity_demo(5,4)
    d["students"][-1].update(majors=["Two"])
    d["sections"].append(section("A2","A",[option("a","M2","R","T",1)],min_size=1))
    b=execute(d,mode="balanced",readiness=True,retain=True)
    a=b["audit"]
    choices=b["solver"]["spare"]
    assert a["K"]==a["N"]==4
    assert len(choices)==2
    assert a["occupancy"]["A2"]["assigned"]==1
    stats=check_packages(d,b["solver"]["plan"],choices)
    assert stats["baseline_N"]==4 and stats["simultaneous_probes"]==2
    wrong=deepcopy(choices)
    wrong["S00001"]=next(iter(wrong.values()))
    with pytest.raises(Invalid):
        check_packages(d,b["solver"]["plan"],wrong)


def test_joint_qualification_reserves_and_pool_cannot_be_reused_for_probes():
    d=capacity_demo(10,4)
    d["sections"][0]["reserves"]={"eligible":5}
    d["students"][0].update(tags=["eligible"])
    b=execute(d,mode="balanced",readiness=True)
    p=b["solver"]["plan"]
    assert check_packages(d,p,b["solver"]["spare"])["simultaneous_probes"]==2
    d["seat_pools"]=[dict(id="limit",sections=["A1"],capacity=5,source="experiment")]
    b=execute(d,mode="balanced",readiness=True)
    cp=b["solver"]
    assert check_packages(d,cp["plan"],cp["spare"])["simultaneous_probes"]==1
    more={u:v for u,v in list(p["assignments"].items())[:2]}
    with pytest.raises(Invalid):
        check_packages(d,cp["plan"],more)


def test_difficult_and_protected_students_still_in_actual_population():
    for seats in (90,94,95,100,101):
        d=capacity_demo(seats)
        b=execute(d,mode="balanced",readiness=True)
        cp=b["solver"]
        proof=check_packages(d,cp["plan"],cp["spare"])
        assert proof["baseline_N"]==100 and proof["baseline_K"]==min(100,seats)
        assert proof["simultaneous_probes"]==int(seats>100)
        assert b["summary"]["pass_95"] is None
