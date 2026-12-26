"""Preflight the registered FIG time menu without solving any trial."""
from copy import deepcopy

import pytest

from ..campus.choices import occurrence
from .day_options import extend
from .day_trials import parents,review
from .ledger import DAYS


@pytest.fixture(scope="module")
def sample():
    return next(parents())


def test_day_menu_preserves_resources_and_dates(sample):
    case,arm,row,doc,prior,base,first=sample
    assert case["id"]=="reference"
    n=0
    for s in doc["sections"]:
        pick=prior["open"].get(s["id"],"CLOSED")
        if s.get("locked"):
            assert s["locked"]==pick
            continue
        n+=1
        assert s["component"]=="DIS"
        start=next(o for o in s["options"] if o["id"]==pick)
        old,=doc["patterns"][start["pattern"]]
        count=len(occurrence(old,doc["calendar"]))
        for alt in s["options"]:
            if alt==start or alt["room"]!=start["room"]:
                continue
            assert dict(alt,id=pick,pattern=start["pattern"])==start
            t,=doc["patterns"][alt["pattern"]]
            assert len(t["days"])==1 and t["days"] in DAYS["days"] and t["start"] in DAYS["starts"]
            assert old!=t and len(occurrence(t,doc["calendar"]))==count>0
    assert (n,len(prior["open"]),len(doc["sections"]))==(78,221,248)
    test=review(doc,prior,base,first,prior,base)
    assert test["prior_guard"] and test["moves"]==[] and not test["prior_improved"]


def test_rejects_prerequisite_drift_and_unapproved_edits(sample):
    _,_,_,doc,prior,base,first=sample
    with pytest.raises(ValueError,match="Unverified"):
        extend(doc,dict(prior,input_hash="stale"))
    broken=deepcopy(prior)
    broken["assignments"]={}
    with pytest.raises(ValueError,match="Enrollment"):
        review(doc,prior,base,first,broken,base)
    s=next(s for s in doc["sections"] if not s.get("locked") and len({o["room"] for o in s["options"]})>1)
    sid=s["id"]
    old=next(o for o in s["options"] if o["id"]==prior["open"][sid])
    wrong=next(o["id"] for o in s["options"] if o["room"]!=old["room"])
    bad=dict(prior,open={**prior["open"],sid:wrong})
    with pytest.raises(ValueError,match="Unregistered"):
        review(doc,prior,base,first,bad,base)
