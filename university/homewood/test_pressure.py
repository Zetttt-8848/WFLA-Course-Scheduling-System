"""Exhaustive capacity assignments and adversarial date/membership changes."""
from copy import deepcopy
from itertools import combinations_with_replacement,product

import pytest

from .check import check_mapping,verify_meeting,verify_histogram
from .pressure import periods,layers,evaluate,deficit


def example():
    def time(start,end,component,days):
        return dict(start=start,end=end,component=component,calendar_dates=days)
    def section(cid,key,seats,*events):
        return dict(course=cid,section=key,section_max=seats,intervals=list(events))
    a,b="2026-09-09","2026-09-16"
    common=time("09:00","09:50","Lecture",[a,b])
    return [section("EN.000","01",8,common,time("12:00","12:30","Lab",[a])),
            section("EN.000","02",9,common,time("12:00","12:30","Lab",[a])),
            section("AS.001","01",12,time("09:20","09:50","Lecture",[a])),
            section("EN.000","03",17,time("09:00","09:50","Lecture",[b])),
            section("AS.002","01",14,time("09:50","10:30","Lecture",[a,b]))]


def rooms(caps):
    return [dict(room_id=str(i),capacity=n) for i,n in enumerate(caps)]


def test_shared_lectures_keep_every_seat_and_do_not_merge_labs_or_different_weeks():
    source=example()
    split=periods(source,"separate")
    shared=periods(source,"joint_lectures")
    assert len(shared)==6 and len(split)==7 and shared[0].seats==17
    volumes=[]
    for label,parts in (("separate",split),("joint_lectures",shared)):
        groups,counts=layers(parts)
        independent=check_mapping(source,parts,groups,label)
        assert counts["max_concurrent"]==(3 if label=="separate" else 2)
        assert counts["occupied_clock_minutes"]==210
        volumes.append(counts["requested_seat_minutes"])
        full=rooms([8,12,15])
        base,profile=evaluate(parts,groups,full)
        closure,_=evaluate(parts,groups,full[:1],profile)
        verify_histogram(base,counts)
        verify_histogram(closure,counts,base)
        verify_meeting(independent,full,base)
        assert closure["extra_missing_room_minutes"]>0
        if label=="joint_lectures":
            assert base["peak_missing"]==2
            assert base["worst"]["threshold"]==17
            assert base["worst"]["eligible"]==0
        changed=deepcopy(base)
        changed["worst"]["date"]="2026-09-17"
        with pytest.raises(ValueError,match="Hall"):
            verify_meeting(independent,full,changed)
        changed=deepcopy(groups)
        next(iter(changed.values()))["minutes"]+=1
        with pytest.raises(ValueError):
            check_mapping(source,parts,changed,label)
    assert volumes[0]==volumes[1]


def test_equality_with_complete_matching_enumeration_on_all_small_threshold_cases():
    def brute(needs,available):
        possible=[[-1]+[i for i,x in enumerate(available) if x>=s] for s in needs]
        best=0
        for chosen in product(*possible):
            selected=[i for i in chosen if i>=0]
            if len(selected)==len(set(selected)):
                best=max(best,len(selected))
        return len(needs)-best
    sets=[u for n in range(5) for u in combinations_with_replacement([1,2,3],n)]
    assert len(sets)==35
    for requests,capacity in product(sets,repeat=2):
        assert deficit(requests,capacity)[0]==brute(requests,capacity)


def test_malformed_source_and_room_aliases_cannot_create_supply():
    source=example()
    source[2]["intervals"][0]["calendar_dates"]*=2
    with pytest.raises(ValueError):
        periods(source,"separate")
    parts=periods(example(),"joint_lectures")
    groups,_=layers(parts)
    with pytest.raises(ValueError,match="directory"):
        evaluate(parts,groups,rooms([17])*2)
    conflict=example()
    conflict[0]["intervals"].append(conflict[0]["intervals"][0].copy())
    with pytest.raises(ValueError,match="repeats"):
        periods(conflict,"joint_lectures")
