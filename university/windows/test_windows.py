"""Ordinary tiny, unregistered lab pairs. Compare the joint objective to direct enumeration."""
from __future__ import annotations

from copy import deepcopy
from itertools import product

import pytest

from ..campus.audit import audit
from ..campus.disrupt import design
from ..campus.metrics import measure
from ..campus.protocol import digest
from ..coordination.fixtures import recovery_system
from ..relief.inputs import Arm, prepare
from ..relief.outcomes import verify_choice
from .authority import Policy, authorize, policies, verify_rights
from .bound import bound
from .experiment import inspect, review_view
from .optimize import solve, value


def tiny(n=1):
    doc, original = recovery_system()
    doc["school_id"] = "small-course.example"
    doc["population"]["enrolled_count"] = 10*n
    doc["students"] = doc["students"][:10*n]
    doc["courses"] = doc["courses"][:n]
    doc["sections"] = doc["sections"][:2*n]
    doc["teachers"] = doc["teachers"][:n+1]
    doc["teachers"][0]["qualified"] = [c["id"] for c in doc["courses"]]
    doc["rooms"] = doc["rooms"][:2*n+2]
    facilities = {r["building"] for r in doc["rooms"]}
    doc["travel"] = {k:{j:10 for j in facilities if k != j} for k in facilities}
    doc["published"] = {s["id"]:"original" for s in doc["sections"]}
    plan = dict(input_hash=digest(doc),open=doc["published"].copy(),
                assignments={p["id"]:original["assignments"][p["id"]] for p in doc["students"]})
    return doc,plan


def exercise(rooms, calendar, kind, n=1):
    doc,initial = tiny(n)
    event = design(doc,initial,kind,"medium",cutoff="2026-09-14",seed=312)
    start,normal = authorize(doc,initial,(rooms,calendar))
    extra = bool(event["new_students"])
    arm = Arm("mini","pair",10) if extra else Arm("mini")
    state = prepare((start,normal,{"mini":event}),arm)
    state["policy"] = Policy(rooms,calendar,"mini",extra)
    return state


@pytest.mark.parametrize("rooms, calendar, kind",[
    ("home","published","travel_delay"),("home","separated","travel_delay"),
    ("west","published","lab_closure"),("west","separated","instructor_absence"),
    ("home","published","section_cancelled")])
def test_all_single_pair_openings(rooms,calendar,kind):
    s = exercise(rooms,calendar,kind)
    d, normal = s["changed"], s["normal"]
    options = [[None,*(o["id"] for o in sec["options"])] for sec in d["sections"]]
    checksum = digest(d)
    candidates = []
    # Every student has exactly the same two fixed 10-seat classes with no
    # individual restrictions. Any nonempty partial cohort can be filled
    # without a further duty and strictly dominates leaving a member out.
    for h,l,all_in in product(*options,(True,False)):
        opening = {k:v for k,v in (("H0",h),("L0",l)) if v}
        plan = dict(input_hash=checksum,open=opening,assignments=normal["assignments"]
                    if all_in else {u:{} for u in normal["assignments"]})
        check = audit(d,plan)
        if not check["valid"]:
            continue
        changed = sum(opening.get(k) != v for k,v in normal["open"].items())
        metrics = measure(d,check)
        danger = sum(x["high_same_day"] > 0 for role in ("student","instructor")
                     for x in metrics[role]["people"].values())
        people = check["K"]
        candidates.append([people if s["intact"] else 0,people if s["affected"] else 0,
                           people,-changed,-len(opening) if not people else 0,-danger])
    limits = bound(s)
    for label in ("unrestricted","capped"):
        capped = label=="capped"
        expect = max((q for q in candidates if not capped or -q[3]<=s["ceiling"]),default=None)
        proposal = solve(s,capped=capped)
        result = review_view(s,label,proposal,limits[label])
        if expect is None:
            assert proposal["status"] == "INFEASIBLE" and result["status"]=="no_schedule_by_bound"
        else:
            assert proposal["score"] == expect and limits[label]["best"] == expect[:4]
            assert proposal["status"] == "OPTIMAL" and result["matched"] and result["absolute"]


def test_protection_and_new_students():
    s = exercise("west","separated","demand_surge",2)
    proposal = solve(s,capped=False)
    result = review_view(s,"unrestricted",proposal,bound(s)["unrestricted"])
    assert result["report"]["K"] == 20+len(s["entrants"])
    assert result["report"]["additional_duty_minutes"] == 240
    bad = deepcopy(proposal)
    bad["score"][-1] -= 1
    with pytest.raises(ValueError):
        review_view(s,"unrestricted",bad,bound(s)["unrestricted"])
    bad = deepcopy(proposal["chosen"])
    a = next(iter(s["entrants"]))
    old = next(u for u in s["intact"] if bad["plan"]["assignments"][u]["R1"][0]
               ["course"] == s["event"]["target_course"])
    students = bad["plan"]["assignments"]
    students[a],students[old] = students[old],students[a]
    with pytest.raises(ValueError,match="Wrong late-start"):
        verify_choice(s,bad,capped=False)


def test_no_substitution_or_increment():
    d, before = tiny()
    original = digest(d)
    for key in product(("home","west"),("published","separated")):
        doc,plan = authorize(d,before,key)
        assert audit(doc,plan)["valid"] and digest(d)==original
        for attack in ("hours","capacity","preference","option","permission"):
            altered = deepcopy(doc)
            if attack == "hours":
                altered["teachers"][0]["max_minutes"] += 1
            elif attack == "capacity":
                altered["sections"][0]["options"][-1]["capacity"] += 1
            elif attack == "preference":
                altered["students"][0]["year"] = "7"
            elif attack == "permission":
                altered["published"]["L0"] = "both-T1"
            else:
                altered["sections"][1]["options"].pop()
            with pytest.raises(ValueError):
                verify_rights(d,before,altered,plan,key)


def test_objective_and_completeness():
    lo = [0,0,0,-22,-22,-121]
    hi = [100,100,110,0,0,0]
    for i in range(6):
        first = lo[:]
        first[i] += 1
        second = lo[:i+1]+hi[i+1:]
        assert value(first)>value(second)
    grid = list(policies({"first":{"new_students":[]},"second":{"new_students":[1]}}))
    assert len(grid)==12 and len({x.name for x in grid})==12
    with pytest.raises(ValueError):
        inspect(dict(name=grid[0].name,pass_95=True,error="absent"),grid[0])
