from copy import deepcopy
from itertools import product
import pytest

from .audit import audit,_tables,_check_route,_peak
from .intervene import adapt,reference
from .balance import capacity,solve,replay_plan,redistribute,TARGET
from .paired import independently_bound,loads,summary,contrasts
from .model import resources


def tiny(n=4,lab=1):
    d=deepcopy(reference("caltech.edu","delay")["input"])
    d["students"]=d["students"][:n]
    for i,p in enumerate(d["students"]):
        p.update(ready=True,blocked=None,band=0,alternate=True,preferred=i%2)
    d.update(resources(n,"normal"))
    d=adapt(d,"delay")
    d["rooms"]={k:v for k,v in d["rooms"].items() if v["family"]!="lab" or k=="R-lab-0"}
    for x in d["pools"].values():
        if x["role"]=="lab":
            x["seats"]=lab
    return d


def test_packing_relaxation_per_band():
    assert capacity({0:25,1:25},2,24)["max_K"]==48
    assert capacity({0:26,1:28},3,24)["max_K"]==52
    for a,b,c in product(range(8),repeat=3):
        optimum=max(min(a,3*i)+min(b,3*j)+min(c,3*(3-i-j))
                    for i in range(4) for j in range(4-i))
        assert capacity(dict(zip(range(3),(a,b,c))),3,3)["max_K"]==optimum


def exhaustive(d,before):
    dates,conflicts,_=_tables(d)
    choices=[[k for k,x in d["pools"].items() if x["role"]==v and x["band"] in (None,0)]
             for v in ("core","lecture","lab","elective")]
    people=d["students"]
    options=[[q for q in product(*choices) if not _check_route(p,q,d,conflicts)]
             +([] if prior else [None]) for p,prior in zip(people,before)]
    def score(order):
        occupied=[r for r in order if r]
        if len({r[2] for r in occupied})!=len(occupied):
            return (-1,)
        hot=[i for i,r in enumerate(order) if r and _peak(d,dates,r)>TARGET]
        return (len(occupied),-sum(bool(before[i]) for i in hot),-len(hot),
                sum(d["pools"][r[-1]]["track"]==people[i]["preferred"] for i,r in enumerate(order) if r))
    return max(score(order) for order in product(*options))


@pytest.mark.parametrize("obstruction",["F","E","A",None])
def test_protected_optimum_against_individual_enumeration(obstruction):
    d=tiny()
    d["students"][0].update(blocked="E",alternate=False,preferred=1)
    d["students"][1].update(blocked=obstruction,alternate=False)
    d["students"][3].update(ready=False)
    prior=[[4],[],[],[]]
    cert,log=solve(d,prior)
    assert log["status"]=="OPTIMAL"
    assert log["capacity"]==independently_bound(d,prior,TARGET)
    q,eq=replay_plan(d,prior,cert)
    a=audit(d,q)
    assert a["valid"] and a["K"]==2 and q["assignments"][0]
    checked=summary(d,{"witness":{"assignments":prior}},q,a,log,eq,TARGET)
    assert checked["protected_hot"]==1
    value=(a["K"],-checked["protected_hot"],-checked["hot"],a["preferred"])
    assert value==exhaustive(d,prior)
    changed=deepcopy(log)
    changed["hot"]+=1
    with pytest.raises(ValueError):
        summary(d,{"witness":{"assignments":prior}},q,a,changed,eq,TARGET)


def test_equal_cell_only_improves_weighted_shortfall():
    d=tiny(5,2)
    for i,p in enumerate(d["students"]):
        p.update(preferred=1,year=1,pace="regular",duration=4,stage="first_time",
                 majors=["A" if i<4 else "B"])
    p=dict(assignments=[[15],[14],[13],[],[]])
    q,step=redistribute(d,[[],[],[],[],[]],p)
    assert not p["assignments"][4] and q["assignments"][4]
    assert step["before"]>step["after"] and len(step["swaps"])==1
    d["students"][-1].update(preferred=0)
    assert redistribute(d,[[],[],[],[],[]],p)[0]==p
    d["students"][-1].update(preferred=1)
    assert redistribute(d,[[1],[1],[1],[],[]],p)[0]==p


def test_no_active_population_and_unchanged_comparison():
    d=tiny()
    prior=[[] for p in d["students"]]
    for p in d["students"]:
        p.update(ready=False)
    certificate,log=solve(d,prior)
    assert log["K"]==0
    p,eq=replay_plan(d,prior,certificate)
    a=audit(d,p)
    assert a["valid"] and not a["student_load_p95"]
    result=summary(d,{"witness":{"assignments":prior}},p,a,log,eq,TARGET)
    assert result["hot"]==0
    z=loads(d,p)
    for role,data in contrasts(z,z).items():
        assert data["paired"]==0 and data["metrics"]["peak"]["old_paired"]["p95"] is None
