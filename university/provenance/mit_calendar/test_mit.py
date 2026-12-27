"""Individual checks on historical sources, protected scope and attainable counting limits."""
from __future__ import annotations
from copy import deepcopy
from itertools import product

import pytest

from .collect import HISTORY, ROOT, SETTINGS, STAFF, read, url
from .tables import render
from .review import (academic, assignment_interval, progress_rows, reconcile_extra, singleton_bounds,
                     teaching, verification)


@pytest.fixture(scope="module")
def data():
    return read(HISTORY)


def test_all_snapshots_and_ledger(data):
    result=verification(data)
    assert (ROOT/"README.md").read_text("utf8")==render(data)
    assert [r["undergraduates"] for r in result["academic"]]==[4547,4602,4530,4361,4638,4657,4576]
    assert result["academic"][2]["second_majors"] == 290
    assert result["academic"][2]["special"] == 14
    assert result["academic"][2]["undeclared_year2"] == 10
    assert result["academic"][2]["published_entries"] == 4820
    rows=list(progress_rows())
    assert len(rows)==len({(r["term"],r["scenario_id"]) for r in rows})==16
    assert all(r["evidence_type"]=="real_partial" and all(r[k] is None
               for k in ("N","K","pass_95","hard_violations")) for r in rows)
    assert "enrollment-second-major" in url(2023,"secondary")


def test_by_year_2019_and_two_unresolved_discrepancies(data):
    assert list(academic(data[2])["standing"].values())==[1107,1151,1131,1038,89]
    assert academic(data[4])["standing_less_major_table"]=={"primary":{"XXI-M":1,"XXI-M2":-1}}
    assert academic(data[5])["standing_less_major_table"]=={"secondary":{"I-ENG":1,"X-ENG":-1}}
    assert data[1]["secondary"]["by_year"]["2"] is None
    assert any(record["blank_years"] for record in data[1]["secondary"]["programs"])


@pytest.mark.parametrize("fault",["graduate","special","standing","repeated","split","people"])
def test_mutations(data,fault):
    d=deepcopy(data[2])
    p=d["primary"]
    if fault=="graduate":
        p["graduate_parts"][1]+=1
    elif fault=="special":
        p["special"]=0
    elif fault=="standing":
        p["undesignated_sophomores"]+=1
    elif fault=="repeated":
        p["programs"].append(p["programs"][0])
    elif fault=="people":
        p["total"] += d["secondary"]["total"]
    else:
        d["check"]["fragments"][0]["total"]+=1
    with pytest.raises(ValueError):
        academic(d)


def test_faculty_tally():
    verified = [teaching(item) for item in STAFF["rows"]]
    assert verified[3]["affiliations"] == 1195 and verified[3]["faculty"] == 1064
    assert verified[3]["reported_shared"] == 131 and verified[3]["staff"] == 2020
    current = teaching(STAFF["current_html"],web=True)
    assert current["affiliations"] == 1246 and current["reported_shared"]==159
    assert current["faculty"]==1087 and current["staff"]==2118
    first = deepcopy(STAFF["current_html"])
    first["overlap_by_unit"] = [146,None,None,None,None,None,None]
    with pytest.raises(ValueError):
        teaching(first,web=True)
    for trial in STAFF["rows"]:
        damaged = deepcopy(trial)
        damaged["schools"][2] += 1
        with pytest.raises(ValueError):
            teaching(damaged)


def test_units_and_proxy_boundaries():
    values = reconcile_extra()
    assert values["singleton_bounds"] == {"term_planning":[3821,4053],"sloan":[71,762]}
    assert values["difference"] == [11,6]
    assert assignment_interval(100,10,10)==[90,99]
    damaged=deepcopy(SETTINGS)
    damaged["adopted_terms"]=3
    with pytest.raises(ValueError):
        reconcile_extra(damaged)
    for n in range(1,9):
        for groups in range(1,n+1):
            counts=[vals.count(1) for vals in product(range(1,n-groups+2),repeat=groups) if sum(vals)==n]
            assert singleton_bounds(n,groups) == [min(counts),max(counts)]
    for n in range(1,5):
        for m in range(1,4):
            all_counts = list(product(range(m+1),repeat=n))
            for missing in range(n*m+1):
                got = [v.count(0) for v in all_counts if sum(v)==missing]
                assert assignment_interval(n,m,missing) == [min(got),max(got)]
