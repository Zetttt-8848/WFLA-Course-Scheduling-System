"""Adversarial tiny joint bounds. No campus data needed."""
from itertools import combinations_with_replacement
from random import Random
import pytest

from .portfolio_check import derive, optimum, slack


def test_monotone_lattice_against_exhaustive_integer_inventory():
    r=Random(261236)
    for _ in range(175):
        n=r.randint(1,5)
        current=sorted([r.randint(1,5) for j in range(n)],reverse=True)
        rules=[]
        for j in range(r.randint(1,6)):
            terms=[[q,r.randint(1,4)] for q in r.sample(range(1,8),r.randint(1,6))]
            rhs=r.randint(1,n*sum(w for q,w in terms))
            rules.append(dict(terms=terms,rhs=rhs))
        answer=optimum(current,rules)
        truth=min(sum(vals) for vals in combinations_with_replacement(range(1,8),n)
                  if all(a>=b for a,b in zip(reversed(vals),current))
                  and all(slack(vals,c)>=0 for c in rules))
        assert truth==answer["seats"]
        assert all(slack(answer["vector"],cut)>=0 for cut in rules)


def test_multiple_capacity_levels_charge_one_missing_period_once():
    # Morning has a single large class. Afternoon has two small classes.
    # No locals. Under one allowed loss one small room alone cannot suffice.
    actual=[dict(begin=x,end=x+20,amount=n,dates=["d"]) for x,n in ((0,40),(40,10),(40,10))]
    allowed={k:set() for k in range(3)}
    cert=[["d",0,[],[[40,12]]],["d",45,[],[[10,12]]]]
    rule=derive(actual,allowed,cert,1)["inequality"]
    assert rule==dict(terms=[[10,1],[40,1]],rhs=2)
    assert slack([10],rule)==-1 and slack([40],rule)==slack([10,10],rule)==0
    assert optimum([10],[rule])["seats"]==40
    # A missed class charged twice costs twice as much in the deduction.
    again=derive(actual,allowed,cert+[cert[0]],1)
    assert again["deducted"]==24
    assert slack([10,10],again["inequality"])==0
    with pytest.raises(ValueError):
        derive(actual,allowed,[["d",1,[],[[40,-1]]]],1)
    with pytest.raises(ValueError):
        derive(actual,allowed,[["d",1,[["missing",1]],[]]],1)
    # A zero-price alternative can remove the large-class charge.
    assert slack([10],derive(actual,{**allowed,0:{"other"}},cert,1)["inequality"])>=0
