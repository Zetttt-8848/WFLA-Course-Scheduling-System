from copy import deepcopy
from fractions import Fraction
from itertools import combinations
from random import Random
import pytest

from .audit import audit
from .coverage_floor import resolution
from .fixtures import capacity_demo, registration_budget
from .protocol import cohort, group_counts
from .schema import Invalid
from .solver import solve


def lowest(groups):
    return min(Fraction(g["K"],g["N"]) for g in groups)


def test_ratio_order_with_incommensurate_denominators():
    for sizes in ([9,16,20,23,31],[9999,10000,10001],[2,4,8,16],[1]):
        scale=resolution(sizes)
        expected=sorted({Fraction(i,n) for n in sizes for i in range(n+1)})
        order=[int(x*scale) for x in expected]
        assert len(set(order))==len(order) and order==sorted(order)


def test_equity_against_raw_exhaustive_subsets():
    rng=Random(11123)
    for _ in range(16):
        seats=rng.randrange(1,8)
        d=capacity_demo(seats,8)
        for p in d["students"]:
            p.update(majors=rng.sample(["A","B","C"],rng.choice([1,2])),
                     disciplines=rng.sample(["X","Y"],rng.choice([1,2])),year=rng.choice(["1","2","5"]))
        roster=cohort(d)[0]
        def possible(chosen):
            outcomes={u:dict(complete=u in chosen) for u in roster}
            return lowest(group_counts(roster,outcomes))
        optimum=max(possible(members) for members in combinations(roster,seats))
        raw=solve(d,mode="fair_flow",retain=True,service_minimum=dict(K=seats,required_met=seats))
        score=audit(d,raw["plan"])
        assert raw["status"]=="OPTIMAL" and score["valid"] and score["K"]==seats
        assert lowest(score["groups"])==optimum
        result=next(s for s in raw["stages"] if s["name"]=="worst_group_scaled")
        assert -result["value"]==int(optimum*raw["ratio_scale"])


def test_small_program_is_not_discarded_for_a_tie():
    d=capacity_demo(95,100)
    for p in d["students"][-5:]:
        p["majors"]=["Small"]
    answer=solve(d,mode="fair_flow")
    a=audit(d,answer["plan"])
    rows={g["labels"][0]:g["K"] for g in a["groups"] if g["axis"]=="major"}
    assert rows=={"Small":5,"General":90} and a["K"]==95
    # The overall line still does not imply 95% in every integer-sized group.
    assert lowest(a["groups"])==Fraction(90,95)


def test_service_limits_never_silently_relax_or_replace_protection():
    d=capacity_demo(9,10)
    assert solve(d,mode="fair_flow",service_minimum=dict(K=10,required_met=9))["status"]=="INFEASIBLE"
    assert solve(d,mode="fair_flow",service_minimum=dict(K=9,required_met=10))["status"]=="INFEASIBLE"
    for wrong in (dict(K=True,required_met=9),{"N":10},dict(K=9,required_met=-1)):
        with pytest.raises(Invalid):
            solve(d,mode="fair_flow",service_minimum=wrong)
    before=solve(d,mode="flow")["plan"]
    protected=solve(d,mode="fair_flow",before=deepcopy(before),match_before=True,carry_mandatory=True,retain=True)
    assert protected["plan"]==before
    with pytest.raises(Invalid):
        solve(d,mode="fair_flow",before=before,service_minimum=dict(K=9,required_met=9))


def test_mandatory_continuation_on_movable_registration_limits():
    d=registration_budget(redistribute=True)
    before=solve(d,mode="published")["plan"]
    run=solve(d,mode="fair_flow",before=before,match_before=True,carry_mandatory=True,retain=True)
    assert audit(d,run["plan"])["K"]==14
    assert run["status"]=="OPTIMAL"
