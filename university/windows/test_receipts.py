"""A sharp edit floor can be stronger than the forced room count."""
from copy import deepcopy
from itertools import product

import pytest

from .hall import hall, trip
from .publication import SUMMARY, confirm, decode, digest, load, progress_rows, verify


def test_hall_all_rectangles():
    # All 3 x 3 incidence relations including repeated rows and the empty graph.
    slots = [("d",x,x+60,"b","r") for x in (0,60,120)]
    for bits in range(1 << 9):
        sets = {i:{s for j,s in enumerate(slots) if (bits>>(3*i+j))&1} for i in range(3)}
        answer=hall(sets)
        best=0
        for x in product(*([None,*z] for z in sets.values())):
            used=[s for s in x if s is not None]
            if len(used)==len(set(used)):
                best=max(best,len(used))
        assert answer["deficiency"]==3-best
        subset=answer["obligations"]
        assert set(map(tuple,answer["slots"]))==set().union(*(sets[i] for i in subset))
        assert len(answer["slots"])+answer["deficiency"]==len(subset)
    assert hall({})["deficiency"]==0
    with pytest.raises(ValueError):
        hall({i:set() for i in range(17)})


def test_walk_order():
    a = ("Mon",540,600,"n","a")
    b = ("Mon",620,680,"s","b")
    t = {"n":{"s":30},"s":{"n":10}}
    assert not trip(a,b,t) and not trip(b,a,t)
    assert trip(("Mon",540,600,"s","b"),("Mon",620,680,"n","a"),t)
    assert trip(a,("Tue",540,600,"s","b"),t)
    assert trip(a,("Mon",630,690,"s","b"),t)
    assert not trip(a,("Mon",599,660,"n","a"),t)


@pytest.fixture(scope="module")
def snapshot():
    data=load()
    summary=confirm(decode(),data)
    assert digest(summary)==SUMMARY
    return {r["name"]:(r,trial) for r,trial in zip(summary["rows"],data["results"],strict=True)}


def test_outcome_states_and_margins(snapshot):
    assert len(snapshot)==112
    rows=list(progress_rows())
    assert len(rows)==len({(r["scenario_id"],r["run_id"]) for r in rows})==224
    assert all(r["pass_95"] is None and r["N"]>=100 and r["evidence_type"]=="synthetic" for r in rows)
    assert sum(r["K"] is None for r in rows)==28
    assert sum(r["K"]==0 for r in rows)==8
    for r in rows:
        if r["K"] is None:
            assert r["status"]=="no_schedule_by_bound"
            assert all(r[x] is None for x in ("hard_violations","recovered","newly_unserved","student_load_p95"))
        else:
            assert r["hard_violations"]==0
    a,_=snapshot["west/published/travel_delay.light/original"]
    b,_=snapshot["west/separated/travel_delay.light/original"]
    assert a["affected"]==100 and b["affected"]==0 and len(b["exposure"]["prevented"])==100
    assert b["visits"]["capped"]["recovery"] is None
    assert b["visits"]["capped"]["K"]==100 and b["visits"]["capped"]["paired"] is None
    assert a["visits"]["unrestricted"]["edited"]==10
    early,_=snapshot["home/published/demand_surge.medium/original"]
    served=early["visits"]["capped"]
    assert served["service"] and not served["group_service"]
    assert served["new_K"]==0 and served["new_N"]==5 and served["K"]==100
    late,_=snapshot["home/published/demand_surge.medium/pair"]
    assert late["visits"]["capped"]["new_K"]==5 and late["N"]==105


def test_four_additional_edits_are_necessary(snapshot):
    gaps=[]
    for key,(r,_) in snapshot.items():
        for view,v in r["visits"].items():
            if v["status"]=="gap":
                gaps.append(key)
                assert view=="unrestricted" and v["total_exact"] and v["minimum_edits"]
                assert not v["terminal"] and v["K"]==80
                h=v["proof"]["hall"]
                assert h["deficiency"]==1 and h["obligations"]==["L4","L5","L6","L7"]
                assert len(h["slots"])==3 and {x[-1] for x in h["slots"]}=={"lab-spare"}
                assert v["edited"]==(12 if r["policy"]["start"]=="separated" else 14)
    assert len(gaps)==4


@pytest.mark.parametrize("change",["K","recovered","hard","exposure","limit","group","people","timing"])
def test_mutations(snapshot,change):
    row,trial=snapshot["west/published/compound.medium/original"]
    row=deepcopy(row)
    v=row["visits"]["unrestricted"]
    if change=="hard":
        v["hard_violations"]=1
    elif change=="exposure":
        row["exposure"]["prevented"]=["invented"]
    elif change=="limit":
        v["proof"]["edit_floor"]-=1
    elif change=="group":
        v["group_table"][0]["N"]+=1
    elif change=="people":
        v["paired"]["both_served"].append("duplicate")
    elif change=="timing":
        row["elapsed_ns"]=0
    else:
        v[change]+=1
    with pytest.raises(ValueError):
        verify(row,trial)
