"""Paired incidence results must survive rechecks against all prior bounds."""
from copy import deepcopy

import pytest

from . import cluster_results as release, projection
from .audit import fingerprint


@pytest.fixture(scope="module")
def data():
    results=release.load()
    assert release.report(results)==release.DOCUMENT.read_text("utf8")
    return results


def test_each_bound_uses_only_a_complete_on_time_assignment(data):
    old=release.weight_results.load()
    assert release.limits(data,old,"joint")== (24,28)
    assert release.limits(data,old,"bracket")== (16,20)
    late=deepcopy(data)
    for item in late["results"]:
        if item["case"]["slots"] in (28,20):
            item["in_time"]=False
            item["elapsed_ns"]=release.study.SECONDS*10**9+1
    release.confirm(late)
    assert release.limits(late,old,"joint")== (24,29)
    assert release.limits(late,old,"bracket")== (16,21)


def test_two_new_losses_survive_in_both_one_slot_short_attempts(data):
    rows=release.by_key(data)
    for scope,k,gains in (("joint",27,45),("bracket",19,23)):
        r=rows[scope,k]["result"]
        assert r["status"]=="unresolved"
        people=r["final"]["totals"]
        assert people["gained"]==gains and people["affected"]==people["lost"]==2
        assert r["controls"][r["selected"]]["affected"]==gains
        assert rows[scope,k+1]["result"]["status"]=="clear"


def test_no_one_receives_official_credit_for_abstract_slots(data):
    values=list(release.progress_rows())
    assert len(values)==len(data["results"])==len({v["scenario_id"] for v in values})==16
    assert all(v["evidence_type"]=="public_simulation" and v["status"]=="observed_only"
               and all(v[k] is None for k in projection.UNSCORED) for v in values)
    assert sum(r["coverage"]["status"]=="clear" for r in values)==7


@pytest.mark.parametrize("bad",["steps","pressure","lost","digest","late","peer","score","assignment","group"])
def test_new_receipt_does_not_excuse_false_aggregate(data,bad):
    packet=deepcopy(data)
    row=packet["results"][3]
    r=row["result"]
    if bad=="steps":
        r["trace"]["steps"]+=1
    elif bad=="pressure":
        r["trace"]["history"][1]["mode"]=7
    elif bad=="lost":
        r["final"]["totals"]["lost"]=0
    elif bad=="digest":
        r["certificate"]="a"*64
    elif bad=="late":
        row["elapsed_ns"]=200*10**9
    elif bad=="peer":
        r["trace"]["pair_incidences"]-=1
    elif bad=="score":
        r["trace"]["score"][0]=0
    elif bad=="assignment":
        r["final"]["assignment_digest"]="b"*64
    else:
        r["final"]["by_level"]["0"]["clean_share"]=0.0
    row["receipt"]=fingerprint(r)
    with pytest.raises(ValueError):
        release.confirm(packet)
