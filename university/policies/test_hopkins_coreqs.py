from copy import deepcopy
import os

import pytest

from . import hopkins, hopkins_coreqs as c


def _row(name,num,limit=18,hour=10,day="2026-09-03"):
    return dict(school_id="jhu.edu",term="2026-fall",course=name,section=f"{num:02d}",
                review_fields=[],credits="1.00",section_max=limit,source="synthetic",
                intervals=[dict(start=f"{hour:02d}:00",end=f"{hour+1:02d}:00",calendar_dates=[day])])


def test_human_review_is_directional_and_not_a_positive_requisite_by_default():
    assert len(c.annotations())==37
    assert c.review(["EN.530.111"])["missing"]==[("EN.530.111",("EN.530.115",))]
    assert c.review(["EN.530.115"])["unresolved_or_outside"]==["EN.530.115"]
    assert c.review(["EN.510.428","EN.510.315"])["missing"]==[("EN.510.428",("EN.510.313",))]
    assert c.review(["AS.374.410","AS.374.402"])["missing"]==[]
    assert c.review(["PY.425.309","PY.050.100"])["missing"]==[]
    for a,b in [("AS.030.225","AS.030.227"),("EN.540.311","EN.540.313"),("EN.553.171","EN.553.672")]:
        result = c.review([a,b])
        assert result["forbidden"]==[(a,b)] and not result["missing"]
        assert result["registration_verified"] is None
    assert c.annotations()["EN.530.232"]["extra_tba_labs"]==4
    assert c.annotations()["EN.580.233"]["credit_exclusion_prior"]==("EN.580.221",)


def test_cut_counts_shared_lecture_once_and_requires_all_encounters():
    root = "EN.530.111"
    rows = [_row(root,1,105,hour=9)] + [_row("EN.530.115",i) for i in range(1,6)]
    report = c.bounds(rows,root)
    assert report["reachable_nominal_by_course"]=={"EN.530.111":105,"EN.530.115":90}
    assert report["simultaneous_packages_at_most"]==90
    assert report["additional_complete_packages_needed_at_least_for_95"]==10
    cloned = deepcopy(rows)
    cloned[1]["intervals"].append(dict(start="09:50",end="10:00",calendar_dates=["2026-09-03"]))
    assert c.bounds(cloned,root)["status"]=={"time_compatible":4,"overlap":1}
    cloned[1]["intervals"][-1]["calendar_dates"]=["2026-09-10"]
    cloned[1]["intervals"][-1]["start"]="09:15"
    cloned[1]["intervals"][-1]["end"]="09:35"
    assert c.bounds(cloned,root)["status"]=={"time_compatible":5}
    cloned[1]["intervals"][-1]["calendar_dates"]=[]
    assert c.bounds(cloned,root)["simultaneous_packages_at_most"] is None
    for bad in [rows[:-1],rows+[rows[0]]]:
        with pytest.raises(ValueError):
            c.bounds(bad,root)
    with pytest.raises(ValueError):
        c.bounds(rows,"EN.540.311")


def test_frozen_counts_and_optional_full_replay():
    snap=c.summary()
    assert snap["flagged_keys"]==sum(snap["key_semantics"].values())==69
    assert snap["key_semantics"]["exclude"]==19
    cases={row["root"]:row for row in snap["cases"]}
    assert len(cases)==7
    assert cases["EN.530.111"]["simultaneous_packages_at_most"]==90
    assert cases["EN.510.311"]["status"]=={"time_compatible":3,"overlap":2}
    assert cases["EN.530.231"]["simultaneous_packages_at_most"] is None
    assert cases["EN.520.230"]["simultaneous_packages_at_most"]==95
    assert cases["EN.580.231"]["simultaneous_packages_at_most"]==120
    folder = os.environ.get("WFLA_JHU_OBSERVATIONS")
    if folder:
        rows=list(hopkins.sections(folder,include_canceled=True))
        assert c.audit(rows)==snap
        with pytest.raises(ValueError):
            c.audit(rows[:-1])
