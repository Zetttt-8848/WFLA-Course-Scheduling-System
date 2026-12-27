"""Check scheduled posts, not headcount or spare teaching capacity."""
from collections import Counter
from copy import deepcopy

import pytest

from . import section_roles as src


def test_posted_staff_and_registration_crosswalk():
    entries=list(src.rows())
    assert Counter(r["school_id"] for r in entries)=={src.CORNELL:22,src.CMU:21,src.PRINCETON:3}
    assert all(r["staff_availability"] is None and r["enrollment_limit"] is None for r in entries)
    cornell=[r for r in entries if r["school_id"]==src.CORNELL]
    assert len({r["ref"] for r in cornell})==22
    assert sum(r["status_code"]=="C" for r in cornell)==1
    assert all(r["listed_slots"] is None for r in cornell if r["component"]=="lecture")
    assert all(r["first"]=="2026-08-24" and r["last"]=="2026-12-07" for r in cornell)
    assert sum(r["previous_room_capacity"] is not None for r in entries if r["school_id"]==src.CMU)==20
    assert len({r["school_id"] for r in src.progress_rows()})==3


def test_posts_are_counted_per_session_including_both_days():
    source=list(src.weekly_tasks())
    posts=Counter()
    occupied=set()
    for r in source:
        school=r["school_id"]
        for t in range(src._minute(r["start"]),src._minute(r["end"])):
            claim=school,r["day"],t,r["room"]
            assert claim not in occupied
            occupied.add(claim)
            if r["listed_slots"]:
                posts[school,r["posted_role"]]+=r["listed_slots"]
    assert posts=={(src.CORNELL,"Instructor"):2000,(src.CMU,"TA"):2200,
                   (src.CMU,"Lecturer"):320,(src.PRINCETON,"TA"):150}
    assert len(occupied)==2200+1270+150


def test_role_count_and_clock_mutation_require_review():
    assert src._clock("11:30–12:20pm",50)==["11:30","12:20"]
    assert src._clock("12:30–1:20pm",50)==["12:30","13:20"]
    data=deepcopy(src.read(src.FILE))
    data["facts"][src.CMU]["sections"][1]["listed_slots"]=99
    data["sources"][src.CMU]["selected_sha256"]=src.digest(data["facts"][src.CMU])
    with pytest.raises((ValueError,AssertionError)):
        src.validate(data)
