from copy import deepcopy
from itertools import product

import pytest

from . import berkeley_cbtf_bound as p


def test_integral_service_and_upper_certificate_on_all_two_by_two_cases():
    options = ((),("1",),("2",),("1","2"))
    for left,right in product(options,repeat=2):
        eligible = {"a":left,"b":right}
        for x,y,c1,c2 in product(range(3),repeat=4):
            demand = {"a":x,"b":y}
            capacity = {"1":c1,"2":c2}
            r = p.allocate(eligible,demand,capacity)
            # Independent enumeration on all four possible flow cells.
            best = max(a+b+c+d for a,b,c,d in product(range(3),repeat=4)
                       if a+b<=x and c+d<=y and a+c<=c1 and b+d<=c2
                       and (not a or "1" in left) and (not b or "2" in left)
                       and (not c or "1" in right) and (not d or "2" in right))
            assert r["served"]==best
            assert r["shortfall"]==x+y-best


def test_do_not_double_count_or_mix_pools():
    assert p.day_ceiling()["daily_ceiling"]==576
    assert p.day_ceiling(pool="reduced_distraction",percent=150)["daily_ceiling"]==80
    assert p.day_ceiling(pool="reduced_distraction",percent=200)["daily_ceiling"]==64
    with pytest.raises(ValueError):
        p.day_ceiling(assigned_seats=88)
    with pytest.raises(ValueError):
        p.allocate({"a":["x","x"]},{"a":1},{"x":2})
    assert len(p.opportunities())==26
    assert len(p.opportunities(include_retakes=True))==39
    assert p.opportunities(include_retakes=True)["COMPSCI 61A/midterm_2/retake"]==(
        "2026-10-19","2026-10-20","2026-11-05","2026-11-06","2026-11-09","2026-11-10")


def test_published_window_bounds_and_input_perturbation():
    a = p.equal_load()
    assert a["maximum_equal_attempts_per_group"]==720
    assert a["one_more"]["cut"]["requested"]==2884
    assert a["one_more"]["cut"]["seats"]==2880
    b = p.equal_load(include_retakes=True)
    assert b["maximum_equal_attempts_per_group"]==384
    assert b["one_more"]["cut"]["days"]==["2026-11-02","2026-11-03"]
    assert p.equal_load(include_retakes=True,stat20_end="syllabus")["maximum_equal_attempts_per_group"]==384
    assert p.equal_load(assigned_seats=36)["maximum_equal_attempts_per_group"]==360
    assert p.equal_load(excluded_dates=("2026-10-01","2026-10-02"))["maximum_equal_attempts_per_group"]==0
    groups = p.opportunities()
    demand = dict.fromkeys(groups,721)
    days = {d:576 for dates in groups.values() for d in dates}
    r = deepcopy(a["one_more"])
    r["cut"]["seats"] += 1
    with pytest.raises(ValueError,match="Upper bound"):
        p.verify(groups,demand,days,r)
    r = deepcopy(a["one_more"])
    r["allocation"] += [r["allocation"][0]]
    with pytest.raises(ValueError,match="allocation"):
        p.verify(groups,demand,days,r)
