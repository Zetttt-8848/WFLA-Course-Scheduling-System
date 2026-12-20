from itertools import combinations

import pytest

from .intake import bounds,disjoint,derive,capacity,buckets
from ..campus.fixtures import cross_listed,capacity_demo,joint_demo


def test_no_summing_people_across_multiple_requirements():
    d=joint_demo(10)
    for s in d["sections"]:
        for x in s["options"]:
            x["capacity"]=9
    new={t["id"] for t in d["students"][-2:]}
    prior={t["id"] for t in d["students"][:-2]}
    b=bounds(d,prior,new)
    assert b["missing"]["value"]==1 and b["increases"]["value"]==2
    assert b["new_upper"]==1 and b["K_upper"]==9 and b["entrant_impossible"]
    with pytest.raises(ValueError):
        bounds(d,prior|new,new)


def test_alternative_bucket_and_alias_share_supply():
    d=cross_listed()
    recorded=list(buckets(d))
    assert len(recorded)==2
    assert sorted(sum(capacity(ss).values()) for _,_,_,ss in recorded)==[30,34]
    protected={t["id"] for t in d["students"][:30]}
    b=bounds(d,protected,{t["id"] for t in d["students"][30:]})
    assert b["K_upper"]==30 and b["new_upper"]==0 and b["increases"]["value"]==4
    d=joint_demo(5)
    for p in d["students"]:
        p["requests"]=[dict(courses=["A","B"],id="which",mandatory=False)]
        p["max_credits"]=p["min_credits"]=3
    grouped=list(buckets(d))
    assert len(grouped)==1 and grouped[0][0]==("A","B")
    assert sum(capacity(grouped[0][3]).values())==10


def test_nonintersecting_loss_arithmetic():
    weights=[10,7,8,2,6]
    ids=[{1,2},{1},{2},{3,4},{2,4}]
    groups=[i for j in range(len(ids)+1) for i in combinations(range(len(ids)),j)]
    actual=max(sum(weights[i] for i in g) for g in groups if
               all(not ids[i]&ids[j] for i,j in combinations(g,2)))
    assert disjoint(weights,ids)["value"]==actual==17


def test_capacity_is_not_always_the_only_limit():
    for name,result in derive("illinois.edu")["assessments"].items():
        b=result["original"]
        assert result["sharp_new"] and result["sharp_K"]
        assert b["capacitated"]["binding"]["course"]=="Core"
        assert b["K_upper"]<=b["time_upper"]
        assert b["whole_impossible"] and b["entrant_impossible"]
        assert not result["room_limit"]["possible_not_proved"]


def test_existing_reservations_still_reduce_usable_capacity():
    d=capacity_demo(100,100)
    d["sections"][0]["occupied"]=2
    prior={t["id"] for t in d["students"][:90]}
    entry={t["id"] for t in d["students"][90:]}
    b=bounds(d,prior,entry)
    assert b["K_upper"]==98 and b["new_upper"]==8 and b["entrant_impossible"]
    assert not b["whole_impossible"] and b["increases"]["value"]==2
