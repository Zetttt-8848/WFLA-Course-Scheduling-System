import os
from itertools import combinations
from random import Random

from .holds import Block,sweep,internal
from . import occupancy


def block(k,i,a,b):
    return Block(str(k),str(i),"X","division",True,"regular_projection",("2026-10-01",),
                 a,b,"B","1",())


def test_exhaustive_minute_arrays_and_pair_multiplicity():
    rng=Random(261250)
    for _ in range(45):
        values=[block(i,1,rng.randint(400,500),rng.randint(501,600)) for i in range(rng.randint(1,12))]
        values.extend((block(13,1,600,710),block(14,1,700,801)))
        n=[sum(b.start<=t<b.end for b in values) for t in range(1440)]
        occupied,repeated,peak,pairs=sweep(values)
        assert (occupied,repeated,peak)==(sum(x>0 for x in n),sum(x>1 for x in n),max(n))
        assert sum(length for _,_,length in pairs)==sum(x*(x-1)//2 for x in n)
        assert len(pairs)==sum(a.start<b.end and b.start<a.end for a,b in combinations(values,2))
    assert not internal([block(7,1,500,540),block(7,2,540,600)])
    assert internal([block(7,1,500,540),block(7,2,535,600)])[0]["overlap_minutes"]==5


def test_print_projection_and_date_phase_limits():
    data=occupancy.load()
    r=occupancy.summary()
    assert (r["numbers"],r["dated"],r["located"],r["basic"])==(7806,7271,6873,3928)
    assert (r["shared_room_ug"],r["shared_label_ug"])==(620,621)
    assert r["confirmed_active_staff"] is r["confirmed_complete_requests"] is None
    assert r["same_phase_statistics"]
    assert {x["unique"] for x in data["internal"]}=={"15375","39285","39290","51725","62810"}
    a,b=(os.getenv("WFLA_AUSTIN_"+x) for x in ("PRINT","NOTES"))
    if a and b:
        assert occupancy.build(a,b)["report"]==data
        from . import holds
        rows=occupancy.austin_notes.sections(a,b)
        components=list(holds.blocks(rows))
        def mixed(items):
            return {x.unique for claims in holds.calendars(items,"room").values() for x in claims
                    if x.ug and any(not y.ug and x.start<y.end and y.start<x.end for y in claims)}
        static=mixed(components)
        assert len(static)==615
        for phase in ("calendar_week","meeting_index"):
            rotating=mixed(holds.split_rooms(components,rows,phase))
            assert static<rotating and len(rotating-static)==5
            assert {b.course for b in components if b.unique in rotating-static}=={"CH 104M"}
