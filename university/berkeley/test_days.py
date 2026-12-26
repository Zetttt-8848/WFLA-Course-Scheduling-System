"""Day-specific protection, including the case where the numerical difference is exactly one."""
from types import SimpleNamespace

import pytest

from .days_policy import limit_days, order, solve


def test_allowance_is_individual_whole_term_not_a_sum():
    brief=dict(peak=90,adjacent=0,days=14)
    routes={"g":{"pre":(None,brief),"a":(None,{**brief,"peak":140}),
            "b":(None,{**brief,"peak":100,"days":15}),"c":(None,{**brief,"days":28}),
            "d":(None,{**brief,"days":29})}}
    audit=SimpleNamespace(routes=routes,cohort=[("id","g",None)],plan=["pre"])
    places={0:{k:k for k in "abcd"}}
    normal={k:1 for k in "abcd"}
    for days,available,chosen in ((0,"a","a"),(1,"ab","b"),(14,"abc","c")):
        assert set(limit_days(audit,{0:"a"},places,days)[0])==set(available)
        picked,_=solve(audit,{0:"a"},(places,normal,normal),("peak","adjacent","days"),days)
        assert picked=={0:chosen}
    assert limit_days(audit,{0:"a"},places,None)==places
    for bad in (-1,True,1.5):
        with pytest.raises(ValueError):
            limit_days(audit,{0:"a"},places,bad)


def test_strict_goal_order_includes_all_eight_priorities():
    def vector(x):
        return [1,0,0,3,1,125,0,x]
    sample={k:vector(i) for i,k in enumerate(("eight","eight_14_days","eight_one_day","protect_days"))}
    order(vector(0),vector(3),sample)
    with pytest.raises(ValueError):
        order(vector(0),vector(3),dict(sample,eight_one_day=vector(0)))
    with pytest.raises(ValueError):
        order(vector(0),vector(3),dict(sample,protect_days=vector(4)))
