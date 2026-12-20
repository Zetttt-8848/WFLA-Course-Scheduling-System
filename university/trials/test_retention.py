from .locations import choices,register
from .profile import generate
from ..campus.choices import Instance
from ..campus.solver import _forced_capacity_bound
from ..campus.fixtures import capacity_demo,course,section,person,option
from ..campus.runner import execute
from ..campus.disrupt import design
from ..campus.recovery import repair
from ..campus.protocol import digest,freeze


def test_saved_incumbents_and_fixed_recovery():
    d=capacity_demo(100)
    original=execute(d,mode="published",retain=True)
    assert original["solver"]["stages"][0]["saved"]>=1
    plan=original["solver"]["plan"]
    e=design(d,plan,"demand_surge","heavy")
    b=repair(d,plan,e,strategies=["global"],service_first=True,retain=True)["methods"]["global"]
    assert b["solver"]["retain_incumbents"] and b["solver"]["stages"][0]["saved"]>=1
    assert b["summary"]["K"]==100 and b["summary"]["hard_violations"]==0
    assert not b["change"]["combined_threshold"]


def test_overlapping_deficits_never_exclude_same_person_twice():
    d=capacity_demo(90)
    d["courses"].append(course("B"))
    d["teachers"][0]["qualified"].append("B")
    d["sections"].append(section("B1","B",[option("x","M2","R","T",90)]))
    d["students"]=[person("s"+str(i),["A","B"]) for i in range(100)]
    assert _forced_capacity_bound(Instance(d))==90
    assert execute(d,retain=True)["summary"]["K"]==90


def test_all_permitted_interventions_preserve_the_original_request_ledger():
    d=generate("illinois.edu")
    cases=list(choices())
    assert len(register()["cases"])==len(d["rooms"])*4+len(d["patterns"])-1
    assert len(cases)==len(set(k for k,c,r in cases))
    before=freeze(d)["demand_hash"]
    for label,c,reason in cases:
        assert freeze(c)["demand_hash"]==before
        assert c["rooms"]==d["rooms"] and c["teachers"]==d["teachers"]
        assert c["travel"]==d["travel"] and c["published"]==d["published"]
        if reason=="physical_capacity":
            op=c["counterfactual"]["option"]
            assert next(r["capacity"] for r in c["rooms"] if r["id"]==op["room"])<op["capacity"]
