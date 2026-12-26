from copy import deepcopy
from collections import Counter
import pytest

from .cancel_audit import Replay,criteria
from .cancel_run import read,PRIOR,FOLDER,grid,verify_event,unpack
from .cancel_bounds import coverage,FILE,Costs
from .cancel_model import Indexed
from .cancel_ledger import dataset,summary,progress_rows
from .econ_check import inspect


def example():
    case,rows=next((a,b) for a,b in grid(read(PRIOR)) if a["scenario_id"]=="econ-050-walk00-isolate")
    records=read(FOLDER/(case["scenario_id"]+".json"))["payload"]["runs"]
    ccn="21857"
    return case,rows["protected"],ccn,dict(records)[ccn]


def test_exact_joint_and_local_results_preserve_every_denominator():
    entries=[x for x,_,_ in dataset()]
    assert len(entries)==9342
    methods={x["method"]:x for x in summary(entries)}
    assert len(methods)==3
    for v in methods.values():
        assert v["cells"]==3114 and v["no_exposure"]==242 and v["exposed"]==2872
        assert v["stable"]==v["timely"]==2872 and v["new_losses"]==0
    assert methods["local"]["recovery_with_limits"]==628
    assert methods["global"]["recovery_with_limits"]==644
    assert methods["global"]["combined_simulation"]==521
    assert methods["global"]["collateral_change"]==22
    joint=[r for r in entries if r["policy"]=="global"]
    assert Counter(r["reason"] for r in joint)=={
        "no_exposure":242,"seat_shortfall":1748,"timing_or_walk":480,"not_proven_below":644}
    assert all(x["recovered"]==x["restored_upper"] for x in joint)
    assert all(r["incident_target"] is None for r in entries if r["affected"]==0)
    assert all(r["pass_95"] is None and r["newly_unserved"]==0 for r in progress_rows())


def test_independent_global_replay_and_recalculation_without_route_price_claims():
    case,source,ccn,entries=example()
    audit=Replay(case,source)
    verify_event(audit,ccn,entries,full=True)
    assert entries[1][1][:3]==[4887,30,0]
    assert entries[2][1][:4]==[4917,30,30,30]
    solver=Indexed(case,audit.plan)
    local,_=solver.solve(ccn,"local")
    delta,_=solver.solve(ccn,"global",local)
    outcome=audit.inspect(ccn,"global",delta)
    full,_,used=inspect(case,audit.materialize(delta))
    assert full["K"]==outcome["K"]==4917 and not used[ccn]
    assert full["student"]["peak"]["p95"]==outcome["student_p95"]
    assert full["assignment_hash"]==outcome["assignment_hash"]
    assert outcome["recovered"]==outcome["unrelated_moved"]==30
    cost=Costs(case,source)
    assert cost.bound(ccn,cost.search(ccn))>=outcome["recovered"]
    with pytest.raises(ValueError,match="price"):
        cost.bound(ccn,{ccn:10})


def test_reject_hidden_students_changed_outcome_duplicates_and_reused_ccn():
    case,source,ccn,rows=example()
    audit=Replay(case,source)
    delta=unpack(rows[2][0],case["N"])
    i=next(iter(audit.affected[ccn]))
    other=next(k for k in delta if k not in audit.affected[ccn])
    broken=delta.copy()
    del broken[i]
    for bad in (broken,delta|{i:audit.plan[i]},delta|{other:""},delta|{i:"invalid"}):
        with pytest.raises(ValueError):
            audit.inspect(ccn,"global",bad)
    with pytest.raises(ValueError):
        audit.inspect(ccn,"local",delta)
    changed=deepcopy(rows)
    changed[2][1][2]=29
    with pytest.raises(ValueError):
        verify_event(audit,ccn,changed,full=True)
    with pytest.raises(ValueError):
        unpack([[3,""],[3,"another"]],case["N"])


def test_strict_incident_and_wall_time_thresholds():
    data=dict(affected=100,recovered=95,unaffected=100,unrelated_moved=2,new_losses=0,N=200,K=195)
    assert criteria(data,30)["combined_target"]
    assert not criteria(data,30.01)["combined_target"]
    assert not criteria(data|{"recovered":94},10)["combined_target"]
    assert not criteria(data|{"unrelated_moved":3},15)["stable"]
    assert criteria(data|{"affected":0,"recovered":0},0)["combined_target"] is None
    with pytest.raises(ValueError):
        criteria(data,float("nan"))
