from copy import deepcopy

import pytest

from ..campus.runner import read
from .econ_bound import bound, FILE, check
from .econ_grid import cases, cohort
from .econ_run import ARCHIVE, encode, decode, replay_case, validate
from .econ_check import compare, eligible, inspect, stats
from .econ_solver import pack
from .econ_ledger import progress_rows


def test_cuts_cover_all_admissible_routes_and_match_the_joint_witness():
    archive=read(ARCHIVE)
    proofs=check(archive,read(FILE))["cases"]
    assert len(proofs)==18 and all(x["gap"]==0 for x in proofs)
    assert sum(100*x["upper"]<95*x["N"] for x in proofs)==5
    costs={"cap":90,"g":100}
    assert bound(costs,{"g":[("cap",)]},{"scale":7,"weights":{"cap":7}})==90
    with pytest.raises(ValueError,match="Unpriced"):
        bound(costs,{"g":[("cap",),("extra",)]},{"scale":7,"weights":{"cap":7}})
    for w in (False,1.0,float("nan"),-1):
        with pytest.raises(ValueError):
            bound(costs,{"g":[("cap",)]},{"scale":1,"weights":{"cap":w}})


def test_every_result_is_simulated_and_every_group_is_retained():
    rows=list(progress_rows())
    assert len(rows)==54
    assert all(r["pass_95"] is None and r["evidence_type"]=="public_simulation" for r in rows)
    assert sum(r["coverage"]["below_95"]==0 for r in rows)==6
    assert all(r["hard_violations"]==0 and r["instructor_load_p95"]==170 for r in rows)
    for row in rows:
        z=row["coverage"]
        if z["method"]=="protected":
            assert z["peak_worse"]==z["adj_worse"]==z["previous_lost"]==z["previous_gains"]==0
            assert z["peak_improved"]>0


def test_protected_assignment_replays_without_model_and_cannot_be_rescored():
    archive=read(ARCHIVE)
    report=validate(archive,full=False)
    reg=report["registration"]
    case=reg["inputs"]["grid"][-1]
    witness=report["cases"][-1]
    replay_case(witness,case,reg)
    r=witness["runs"][-1]
    assert r["score"]["K"]==4565 and r["score"]["N"]==4825
    assert r["score"]["pairs_complete"]==479
    assert any(g["courses"]==["ECON 101A","ECON 140"] and g["K"]==0 and g["N"]==42
               for g in r["score"]["groups"])
    altered=deepcopy(witness)
    altered["runs"][0]["score"]["K"]+=1
    with pytest.raises(ValueError,match="Reconstruction"):
        replay_case(altered,case,reg)
    with pytest.raises(ValueError,match="Invalid allocation run"):
        decode([["",True]],1)
    with pytest.raises(ValueError,match="Truncated"):
        decode(r["plan"][:-1],case["N"])
    assert encode(decode(r["plan"],case["N"]))==r["plan"]


def test_capacity_missing_partial_and_wrong_id():
    case=next(iter(cases()))
    plan,log=pack(case,"coverage")
    assert log["status"]=="OPTIMAL"
    assert inspect(case,plan)[0]["K"]==5241
    indexes=[i for i,(_,group,_) in enumerate(cohort(0)) if group==("ECON 100A",)]
    bad=plan.copy()
    for i in indexes:
        bad[i]=next(iter(eligible(("ECON 100A",),0,"isolate")[0]))
    with pytest.raises(ValueError,match="Capacity"):
        inspect(case,bad)
    for key in (False,"fake",plan[indexes[0]]+"+12345"):
        bad=plan.copy()
        bad[indexes[0]]=key
        with pytest.raises(ValueError):
            inspect(case,bad)
    with pytest.raises(ValueError,match="truncated"):
        inspect(case,plan[:-1])


def test_timing_and_daily_distributions_use_adjacent_personal_events():
    def event(start,loc="X",when="2026-09-09"):
        return (when,start,start+80,loc,"q")
    assert stats([event(500),event(590,"Y")],15) is None
    assert stats([event(500),event(590,"Y")],10)["adjacent"]==1
    assert stats([event(500),event(500,when="2026-09-10")],15)["peak"]==80
    old={"sim-01":{"peak":80,"adjacent":0}}
    with pytest.raises(ValueError,match="swapped"):
        compare(old,{"sim-02":old["sim-01"]},True)
    with pytest.raises(ValueError,match="protection"):
        compare(old,{"sim-01":{"peak":100,"adjacent":0}},True)
