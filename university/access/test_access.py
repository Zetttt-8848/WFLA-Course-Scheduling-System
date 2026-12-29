"""Independent small-instance checks on additions, experience and existing rights."""
from copy import deepcopy
from itertools import product
import math

import pytest

from ..campus import fixtures as f
from ..campus.audit import audit
from ..campus.protocol import digest
from ..campus.schema import Invalid
from .engine import extend
from .review import PRIORITIES, evaluate


def blank(doc):
    return dict(input_hash=digest(doc), open=dict(doc["published"]),
                assignments={p["id"]: {} for p in doc["students"] if not p.get("no_demand_reason")})


def award(c):
    return [{"course": c, "sections": [c+"1"]}]


def three(*, n=2, closed=True, split=False):
    doc = f.system("first-service", n)
    courses = ("A", "B", "C") if closed else ("A", "B")
    doc["students"] = [f.person(f"s{i}", courses) for i in range(n)]
    doc["courses"] = [f.course(c) for c in courses]
    doc["rooms"] = [f.building("R", 10)]
    doc["teachers"] = [f.staff("T", list(courses))]
    doc["sections"] = [f.section(c+"1", c, [f.option("p", t, "R", "T", 1)], required=True)
                       for c, t in zip(("A", "B"), ("M1", "T1" if split else "M2"), strict=True)]
    doc["published"] = {"A1": "p", "B1": "p"}
    return doc


def test_minimize_zero_without_removing_a_single_enrollment():
    doc = three()
    base = blank(doc)
    r = extend(doc, base)
    info = r["report"]
    assert info["before"]["zero"] == 2 and info["after"]["zero"] == 0
    assert info["after"]["one"] == info["first_service"] == 2
    assert info["new_complete"] == info["after"]["K"] == 0
    assert info["pass_95"] is None and info["hard_violations"] == 0
    assert r["receipt"]["search_finished"] and r["receipt"]["changed"]
    assert evaluate(doc, base, r["plan"]) == info
    base["assignments"]["s0"] = {"R1": award("A"), "R2": award("B")}
    same = extend(doc, base)
    assert same["plan"] == base and same["report"]["after"]["zero"] == 1
    # Equal seats and equal K do not authorize taking a previously issued item.
    with pytest.raises(Invalid, match="removed"):
        evaluate(doc, base, r["plan"])


def test_full_before_any_and_priority_for_affected_completions():
    doc = three(closed=False)
    doc["students"][1]["graduating"] = True
    result = extend(doc, blank(doc), affected=["s0"])
    info = result["report"]
    assert info["after"]["K"] == info["after"]["zero"] == 1
    assert info["new_complete"] == info["added_recoveries"] == 1
    assert info["completed_now_ids"] == info["first_service_ids"] == ["s0"]
    assert extend(doc, blank(doc))["report"]["completed_now_ids"] == ["s1"]


def test_seat_ceiling_is_binding_and_no_fictitious_pass():
    doc = f.capacity_demo()
    ref = blank(doc)
    for uid in sorted(ref["assignments"])[:40]:
        ref["assignments"][uid]["R1"] = award("A")
    initial = deepcopy(ref)
    result = extend(doc, ref)
    assert initial == ref
    info = result["report"]
    assert info["first_service"] == info["new_complete"] == 50
    assert info["after"]["K"] == 90 and info["after"]["zero"] == 10
    assert info["after"]["one"] == 90 and info["after"]["partial"] == 0
    assert info["paired"]["joint_complete"]["peak"]["difference"]["n"] == 40
    assert info["pass_95"] is None and result["receipt"]["menus"] == 2
    result["plan"]["assignments"]["S00000"].clear()
    assert initial == ref


@pytest.mark.parametrize("eligible,expected", [(0, 25), (2, 27), (5, 30), (9, 30)])
def test_crosslist_lab_and_protected_seats(eligible, expected):
    doc = f.cross_listed(eligible)
    r = extend(doc, blank(doc))
    assert r["report"]["after"]["K"] == r["report"]["first_service"] == expected
    groups = [a for u in r["plan"]["assignments"].values() for a in u.values()]
    assert all(set(items[0]["sections"]) == {"A1", "L1"} for items in groups)
    damaged = deepcopy(r["plan"])
    next(a for u in damaged["assignments"].values() for a in u.values())[0]["sections"].remove("L1")
    with pytest.raises(Invalid, match="audit"):
        evaluate(doc, blank(doc), damaged)


def test_high_intensity_protection_and_unchanged_teachers():
    doc = f.concentration(1)
    base = blank(doc)
    open_grid = extend(doc, base, guard=False)
    guarded = extend(doc, base)
    assert open_grid["report"]["after"]["K"] == 1
    assert guarded["report"]["after"]["K"] == 0
    assert guarded["report"]["after"]["assigned_units"] == 1
    assert guarded["report"]["paired"]["instructors"]["peak"]["worse"] == 0
    assert open_grid["report"]["paired"]["everyone"]["adjacent_high"]["worse"] == 1
    with pytest.raises(Invalid, match="protection"):
        evaluate(doc, base, open_grid["plan"])
    doc["published"].update(B1="spread", C1="spread")
    spread = extend(doc, blank(doc))
    assert spread["report"]["after"]["K"] == 1
    assert spread["report"]["paired"]["everyone"]["adjacent_high"]["worse"] == 0
    other = deepcopy(open_grid["plan"])
    other["open"]["B1"] = "spread"
    with pytest.raises(Invalid):
        evaluate(doc, blank(doc), other, guard=False)


def test_exhaustive_two_class_access_networks():
    # This oracle enumerates the owners of each single seat. It never uses
    # Instance.routes, CP-SAT or the optimizer's priority-vector compiler.
    for bits in range(16):
        doc = three(closed=False, split=True)
        doc["courses"][0]["requires_tags"] = ["may_A"]
        doc["courses"][1]["requires_tags"] = ["may_B"]
        for i, p in enumerate(doc["students"]):
            p["tags"] = ["may_"+c for j, c in enumerate("AB") if bits & 1 << (2*i+j)]
            p["graduating"] = bool(i)
        outcomes = []
        for destinations in product((-1, 0, 1), repeat=2):
            if any(k >= 0 and not bits & 1 << (2*k+j) for j, k in enumerate(destinations)):
                continue
            a, b = (destinations.count(i) for i in (0, 1))
            complete = int(a == 2) + int(b == 2)
            served = int(a > 0) + int(b > 0)
            # Five shared groups of two and a singleton affected cohort.
            recovery = int(a == 2)
            worst = min(5000*complete, 10000*recovery)
            represented = 5*int(complete > 0)+recovery
            outcomes.append((complete, recovery, int(b == 2), a+b, served, complete,
                             served, worst, represented, recovery, a+b, a+b, 0, 0, 0, 0, -180*served))
        answer = extend(doc, blank(doc), affected=["s0"], detail=False)
        scores = answer["report"]["priorities"]
        assert tuple(scores[name] for name in PRIORITIES) == max(outcomes)
        assert answer["receipt"]["search_finished"]


def test_named_first_choice_and_multiple_approvals_are_not_the_same():
    doc = three(closed=False, split=True)
    # Only one first-choice seat is available. Both can complete the request.
    for p in doc["students"]:
        p.update(requests=[dict(id="R", courses=["A", "B"], primary=["A"])], min_credits=3)
    info = extend(doc, blank(doc))["report"]["after"]
    assert info["first_choices"] == info["approved_alternatives"] == 1
    assert info["inferred_primary_people"] == 0
    assert info["zero_primary"] == 1 and info["zero"] == 0 and info["K"] == 2
    doc["students"][1]["requests"][0].pop("primary")
    assert extend(doc, blank(doc))["report"]["after"]["inferred_primary_people"] == 1


def test_partial_choice_set_can_only_grow():
    doc = three(n=1, closed=False, split=True)
    p = doc["students"][0]
    p["requests"] = [dict(id="R", courses=["A", "B"], count=2)]
    old = blank(doc)
    old["assignments"]["s0"] = {"R": award("B")}
    new = extend(doc, old)
    assert new["report"]["new_complete"] == 1 and new["report"]["first_service"] == 0
    assert len(new["plan"]["assignments"]["s0"]["R"]) == 2
    reordered = deepcopy(new["plan"])
    reordered["assignments"]["s0"]["R"].reverse()
    assert evaluate(doc, old, reordered)["after"]["K"] == 1


def test_authenticity_inputs_and_incidents_stay_separate():
    doc = f.capacity_demo(n=2, seats=1)
    doc["students"][1]["incomplete"] = True
    plan = blank(doc)
    run = extend(doc, plan)
    assert run["report"]["after"]["incomplete_information"] == 1
    assert run["report"]["after"]["N"] == 2 and run["report"]["after"]["zero"] == 1
    with pytest.raises(Invalid, match="affected"):
        extend(doc, plan, affected=["missing"])
    with pytest.raises(Invalid, match="affected"):
        extend(doc, plan, affected=["S00001", "S00001"])
    changed = deepcopy(doc)
    changed["students"].pop()
    with pytest.raises(Invalid):
        extend(changed, plan)
    damaged = deepcopy(plan)
    damaged["assignments"].pop("S00001")
    with pytest.raises(Invalid):
        extend(doc, damaged)


@pytest.mark.parametrize("settings", [{"route_limit": 1}, {"seconds": 1.e-10}, {"memory_mib": 1}])
def test_always_keep_checked_fallback(settings):
    doc = three(closed=False)
    old = blank(doc)
    result = extend(doc, old, **settings)
    assert result["plan"] == old and audit(doc, result["plan"])["valid"]
    assert not result["receipt"]["search_finished"] and result["receipt"]["limit"]
    assert result["receipt"]["status"] in {"FALLBACK", "OVER_BUDGET"}
    assert result["report"]["pass_95"] is None


@pytest.mark.parametrize("settings", [{"seed": True}, {"seconds": 0}, {"seconds": math.nan},
                                      {"guard": 1}, {"route_limit": False}])
def test_no_coercion_of_run_settings(settings):
    doc = three()
    with pytest.raises(Invalid):
        extend(doc, blank(doc), **settings)


def test_group_floor_beats_wiping_out_a_whole_major():
    d = f.capacity_demo(n=10, seats=5)
    for i, p in enumerate(d["students"]):
        p["majors"] = ["Research" if i < 2 else "Studio"]
    run = extend(d, blank(d))
    assert run["report"]["priorities"]["worst_group_bp"] == 5000
    assert [(g["labels"][0], g["after_K"]) for g in run["report"]["access_groups"]
            if g["axis"] == "major"] == [("Studio", 4), ("Research", 1)]
    assert run["report"]["after"]["K"] == 5
    # Previously assigned students still cannot be displaced to increase the floor.
    held = blank(d)
    for u in sorted(held["assignments"])[2:7]:
        held["assignments"][u] = {"R1": award("A")}
    assert extend(d, held)["report"]["priorities"]["worst_group_bp"] == 0


def test_external_usage_and_shared_pool_bind_before_section_limits():
    d = f.capacity_demo(n=100, seats=90)
    d["sections"][0]["occupied"] = 5
    d["seat_pools"] = [dict(id="combined", sections=["A1"], capacity=84,
                            outside=7, source="fixed synthetic outside use")]
    ref = blank(d)
    ref["assignments"]["S00001"] = {"R1": award("A")}
    r = extend(d, ref)
    assert r["report"]["after"]["K"] == 72
    assert r["report"]["new_complete"] == 71
    assert r["receipt"]["status"] == "OPTIMAL"


def test_an_atomic_request_cannot_produce_partial_access():
    d = three(n=1)
    d["students"][0]["atomic_requests"] = [dict(id="all", requests=["R1", "R2", "R3"],
                                                  source="same registration package")]
    assert extend(d, blank(d))["report"]["after"]["zero"] == 1
