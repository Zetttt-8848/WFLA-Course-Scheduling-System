"""Grid logic and export checks independent of benchmark outcomes."""
from copy import deepcopy
import pytest

from .design import SPEC, build, identity
from .run import expand,compress
from ..campus.fixtures import capacity_demo
from ..campus.solver import solve


def test_counterfactual_is_exactly_one_seat():
    below,at=SPEC["cases"][-3:-1]
    assert (below["limit"],at["limit"])==(9499,9500)
    a,b=build(below),build(at)
    assert identity(below,a)["demand_hash"]==identity(at,b)["demand_hash"]
    assert a["students"]==b["students"] and a["teachers"]==b["teachers"] and a["rooms"]==b["rooms"]
    a["scenario_id"]=b["scenario_id"]
    deltas=[]
    for p,q in zip(a["sections"],b["sections"]):
        for x,y in zip(p["options"],q["options"]):
            if x["capacity"]!=y["capacity"]:
                deltas.append(y["capacity"]-x["capacity"])
                x["capacity"]=y["capacity"]
    assert deltas==[1] and a==b


def test_compact_roster_checks_each_id_and_its_assignment():
    doc=capacity_demo(3,5)
    plan=solve(doc,mode="flow")["plan"]
    ids=sorted(plan["assignments"])
    packed=compress(plan,ids)
    assert expand(packed,ids)==plan
    for corrupt in ("reorder","bad_index","drop"):
        c=deepcopy(packed)
        if corrupt=="reorder":
            c["by_id"]=[1-v for v in c["by_id"]]
        elif corrupt=="bad_index":
            c["by_id"][-1]=-1
        else:
            c["by_id"].pop()
        with pytest.raises(ValueError):
            expand(c,ids)
