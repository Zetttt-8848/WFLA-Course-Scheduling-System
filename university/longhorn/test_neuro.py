"""A small independent shared-pool example and the immutable ordinal witness archive."""
from copy import deepcopy
from itertools import product
import os

import pytest

from ..campus.protocol import digest
from .neuro_audit import Audit,collision
from .neuro_data import CFG,ORDER,Meeting,Option,Study,compatible,diagram,simultaneous,read_local
from .neuro_run import load,read,ARCHIVE,restore,pack,validated,keys
from .neuro_ledger import outcomes,summary,requested_order


def fixture():
    slots=tuple(tuple(f"{10000+i*100+j}" for j in range(2)) for i in range(6))
    # Registration numbers differ, but both CS lectures claim the same room-hour.
    examiner=Audit.__new__(Audit)
    examiner.raw={}
    examiner.gap=0
    examiner.time={}
    examiner.labels={}
    examiner.final={}
    examiner.group={}
    examiner._loads={}
    options={}
    for slot,values in enumerate(slots):
        for j,k in enumerate(values):
            start=480+60*slot
            bldg="X" if slot==0 else f"T{slot}"
            room="101" if slot==0 else str(300+j)
            source=dict(candidate_dates=["2026-09-08"],building=bldg,room=room,
                        start=f"{start//60:02d}:00",teachers=[])
            course=CFG["slots"][slot][0]
            credit=[3,4,3,1,3,3][slot]
            examiner.raw[k]=dict(course=course,units=credit,meetings=[source])
            examiner.labels[k]=()
            examiner.group[k]=slot
            examiner.time[k]={"2026-09-08":[(start,start+60,bldg,room)]}
            options[k]=Option(k,slot,course,credit,(Meeting(1,start,start+60,bldg,room),))
    return slots,examiner,Study("print","calendar_week",0,("2026-09-08",),options,
                 tuple(slots[i] for i in ORDER),{},"demo")


def test_individual_routes_do_not_create_extra_seats():
    from .neuro_pack import Paths
    slots,audit,study=fixture()
    assert diagram(study).total==len(list(product(*slots)))==64
    assert simultaneous(study)==(slots[0],)
    a,b=tuple(zip(*slots,strict=True))
    assert audit.bound(2,1)==(1,[list(slots[0])])
    with pytest.raises(ValueError,match="room pool"):
        audit.verify(2,1,[a,b])
    with pytest.raises(ValueError,match="number pool"):
        audit.verify(2,1,[a,a])
    with pytest.raises(ValueError,match="Incomplete"):
        audit.verify(2,1,[a[:-1],()])
    with pytest.raises(ValueError,match="denominator"):
        audit.verify(2,1,[a])
    result,loads=audit.verify(2,1,[a,()])
    assert result["K"]==1 and not result["simulated_threshold"]
    with pytest.raises(ValueError,match="identities"):
        audit.verify(2,1,[(),b],loads)
    plan,_,log=Paths(study).initial_plan(2,1,1)
    assert plan[1]==() and log["status"]=="OPTIMAL"
    assert tuple(requested_order(plan[0]))==a
    assert requested_order(())==[None]*6
    with pytest.raises(ValueError):
        requested_order(a[:-1])
    assert audit.verify(2,1,plan)[0]["K"]==1
    assert audit.verify(2,2,[a,b])[0]["simulated_threshold"]


def test_ends_are_exclusive_but_transfer_and_finals_are_hard():
    x=Option("1",0,"X",3,(Meeting(0b011,480,550,"A","1"),),("2026-12-08",540,600))
    def other(day,site,exam=None):
        return Option("2",1,"Y",3,(Meeting(day,550,620,site,"1"),),exam)
    assert compatible(x,other(0b100,"B"),15)
    assert compatible(x,other(0b001,"A"),15)
    assert not compatible(x,other(0b001,"B"),15)
    assert not compatible(x,other(0b100,"A",("2026-12-08",599,620)),0)
    assert collision((480,550,"A"),(550,620,"B"),15)


def test_published_bounds_identity_order_and_aggregate_integrity():
    panels=load()
    stats=summary(panels)
    assert stats["panels"]==24 and stats["cells"]==216
    assert stats["capacity_bound"]==stats["peak_bound"]==216
    assert stats["real_results"] is None and stats["simulated_threshold"]==72
    assert panels[0]["graph"]["complete"]==369318320
    assert len(list(outcomes(panels)))==432
    assert all(r["pass_95"] is None for r in outcomes(panels))
    first=read(ARCHIVE)["panels"][0]
    n=first["payload"]["cases"][0]["N"]
    plan=first["payload"]["cases"][0]["first"]["plan"]
    assert pack(restore(plan,n))==plan
    for change in ("students","seat","objective"):
        record=deepcopy(first)
        row=record["payload"]["cases"][0]
        if change=="students":
            row["first"]["plan"][0][0]-=1
        elif change=="seat":
            row["protected"]["audit"]["max_pool_use"]+=1
        else:
            row["protected"]["log"]["objective"][0]-=1
        record["sha256"]=digest(record["payload"])
        with pytest.raises(ValueError):
            validated(record,next(keys()))


def test_original_evidence_rebuild_when_available():
    inputs=[os.environ.get("WFLA_AUSTIN_"+key) for key in ("PRINT","NOTES","HB")]
    if not all(inputs):
        pytest.skip("Local authorized print, annotation and HB projections required")
    rows,docs=read_local(*inputs)
    exam=Audit(rows,docs,"print","calendar_week",0)
    assert exam.daily_certificate()["minimum_total"]==17640
    first=load()[0]
    for case in first["cases"]:
        prior=None
        for mode in ("first","protected"):
            solution=case[mode]
            plan=restore(solution["plan"],case["N"])
            for selection in set(plan)-{()}:
                assert [exam.group[v] for v in requested_order(selection)]==list(range(6))
            checked,profile=exam.verify(case["N"],case["q"],plan,prior)
            assert checked==solution["audit"]
            prior=profile
