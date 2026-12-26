"""Count each public registration key once even when it contributes several meetings."""
import os
import pytest
from .observation import observed,project,cases,select,progress_rows


def test_homewood_design_covers_each_closure_separately():
    study=list(cases())
    trials=list(progress_rows())
    assert len({item["scenario_id"] for item in trials})==len(trials)==len(study)==68
    assert all(r["status"]=="registered" and "K" not in r and "N" not in r for r in trials)
    base={(p["identity"],p["pool"]):resources for p,resources in study if p["closed"] is None}
    assert len(base)==4
    assert {len(r) for r in base.values()}=={85,88}
    for p,items in study:
        assert all(not r["renovation_notice"] and r["building"]!=p["closed"] for r in items)
        assert items==[r for r in base[p["identity"],p["pool"]] if r["building"]!=p["closed"]]
        assert len(items)==p["rooms"] and sum(r["capacity"] for r in items)==p["seats"]


def test_unique_keys_and_held_records():
    x=dict(course="EN.001.001",term="2026-fall",section="01",school="Whiting",level="Lower",
           review_fields=[],location="Homewood Campus",method="In-person",section_max=3,known_canceled=False,
           intervals=[dict(start="10:00",end="10:50",component="Lecture",
                           calendar_dates=["2026-09-08"],prior_place=None)])
    data=project([x,dict(x,section="02",location="Peabody"),dict(x,section="03",review_fields=["conflict"])])
    chosen,counts=select(data)
    assert len(chosen)==1 and counts["search_keys"]==3
    assert counts["other_campuses"]=={"Peabody":1} and counts["held_for_review"]=={"conflict":1}
    with pytest.raises(ValueError,match="Conflicting"):
        select(data+[x])


@pytest.mark.skipif(not os.getenv("WFLA_JHU_OBSERVATIONS"),reason="Local frozen public-course observations needed")
def test_all_homewood_rows_match_archived_sources():
    rows,summary=observed(os.environ["WFLA_JHU_OBSERVATIONS"])
    assert len(rows)==1610 and sum(len(r["intervals"]) for r in rows)==2047
    assert summary["search_keys"]==2529 and summary["courses"]==919
    assert summary["meeting_instances"]==45245
    assert summary["other_campuses"]=={"Peabody":187}
    assert sum(summary["held_for_review"].values())==732
    assert summary["observed_demand"] is None
