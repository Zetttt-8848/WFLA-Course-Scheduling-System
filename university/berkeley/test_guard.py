"""A separate enumeration charges overflow by actual section, not by solver arcs."""
from collections import Counter
from itertools import product
from random import Random

import pytest

from .guard_model import allocate
from .guard_check import certificate, total, ZERO


def validate_exact(rows,normal,extra):
    best=[]
    for labels in product(*rows.values()):
        counts=Counter(labels)
        if any(counts[k]>normal[k]+extra[k] for k in normal):
            continue
        fees=sum(max(0,counts[k]-normal[k]) for k in normal)
        price=total(r[k] for k,r in zip(labels,rows.values(),strict=True))
        best.append((fees,price))
    if not best:
        return False
    fees,price=min(best)
    match,_=allocate(rows,normal,extra,fees)
    assert set(match)==set(rows)
    assert total(rows[i][k] for i,k in match.items())==price
    assert sum(max(0,n-normal[k]) for k,n in Counter(match.values()).items())==fees
    certificate(match,rows,normal,extra)
    return True


def test_lexicographic_min_cost_protected_guards_enumeration():
    rng=Random(261238)
    valid=0
    for loop in range(160):
        normal={k:rng.randint(0,3) for k in "xyz"}
        extra={k:rng.randint(0,3) for k in "xyz"}
        rows={}
        for i in range(rng.randint(1,6)):
            if i and i%3==0:
                rows[i]=dict(rows[0])
            else:
                rows[i]={k:tuple(rng.randint(0,b) for b in (1,1,100,15,7,10**25,15,1))
                         for k in normal if rng.randint(0,3)}
                if not rows[i]:
                    rows[i]={"z":ZERO}
        valid+=validate_exact(rows,normal,extra)
    assert valid>100


def test_protect_each_person_before_prioritizing_total_peak():
    fee={"m":0,"n":0}
    cap={"m":1,"n":1}
    moderate=(0,0,0,0,0,75,0,1)
    heavy=(0,0,0,0,0,190,0,0)
    rows={3:{"m":heavy,"n":moderate},7:{"m":moderate,"n":heavy}}
    chosen,log=allocate(rows,fee,cap,2)
    assert chosen=={3:"n",7:"m"} and log["status"]=="OPTIMAL"
    with pytest.raises(ValueError,match="negative cycle"):
        certificate({3:"m",7:"n"},rows,fee,cap)
    del rows[7]["m"]
    assert allocate(rows,fee,cap,2)[0]=={3:"m",7:"n"}
    with pytest.raises(ValueError):
        allocate(rows,fee,cap,1)
    assert allocate({},fee,cap,0)[1]["status"]=="EMPTY"


def test_known_protected_identity_is_checked_before_seat_reassignment():
    from types import SimpleNamespace
    from .guard_model import optimize
    from .guard_check import review
    normal=dict(peak=60,adjacent=0,days=10)
    shared=SimpleNamespace(routes={"g":{"a":(None,normal),"m":(None,{**normal,"peak":80}),
                                  "n":(None,{**normal,"days":12})}},
                           cohort=[("sample","g",None)],plan=["a"],keys=tuple(normal))
    network=({0:{"m":"m","n":"n"}},{"m":1,"n":1},{"m":1,"n":1})
    assert optimize(shared,{0:"m"},network,("peak","adjacent"))[0]=={0:"n"}
    assert optimize(shared,{0:"m"},network,tuple(normal))[0]=={0:"m"}
    with pytest.raises(ValueError,match="population"):
        review(shared,"a",{0:"m"},{3:"n"},network,tuple(normal))
