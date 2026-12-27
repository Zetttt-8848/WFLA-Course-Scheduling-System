"""Tiny, separately generated instances. No selection on a measured exercise result."""

from copy import deepcopy
from itertools import product

import pytest

from ..campus.audit import audit
from ..campus.disrupt import design
from ..campus.protocol import digest
from ..confirmation.rehearsal import example
from .ceiling import upper
from .inputs import Arm, arms, prepare, published
from .outcomes import baseline_welfare, individual_loads, verify_choice
from .planner import optimize


def trial(what="travel_delay", level="medium", *, seed=301, single=False):
    doc, normal = example()
    if single:
        doc["school_id"] = "one-workshop.example"
        doc["population"]["enrolled_count"] = 1
        doc["students"] = [doc["students"][0]]
        doc["sections"] = doc["sections"][:2]
        for s in doc["sections"]:
            for choice in s["options"]:
                choice["capacity"] = 1
        doc["courses"] = doc["courses"][:1]
        doc["teachers"] = doc["teachers"][:2]
        doc["teachers"][0]["qualified"] = ["A0"]
        doc["published"] = {"H0":"original", "L0":"original"}
        normal = dict(input_hash=digest(doc), open=doc["published"].copy(),
                      assignments={"U0-0":normal["assignments"]["U0-0"]})
    event = design(doc,normal,what,level,cutoff="2026-09-14",seed=seed)
    return doc,normal,{"case":event}


def test_registration_includes_failures_and_all_separate_extensions():
    a,b,events = published()
    units = list(arms(events))
    assert len(units)==len(set(units))==94
    assert sum(x.treatment=="original" for x in units)==22
    assert sum(x.treatment=="pair" for x in units)==60
    assert len(a["students"])==len(b["assignments"])==100


@pytest.mark.parametrize("event",["travel_delay","lab_closure","instructor_absence","section_cancelled"])
def test_single_pair_exhausts_all_openings_and_all_allocations(event):
    context = prepare(trial(event,single=True),Arm("case"))
    d = context["changed"]
    reference = context["normal"]
    got = optimize(context)
    bounds = upper(context)
    alternatives = [[None]+[o["id"] for o in s["options"]] for s in d["sections"]]
    candidates = []
    # No pruning or inference. The campus checker decides whether each of
    # (6 + 1)^2 times two printed schedules is valid, including every partial opening.
    for h,l,participate in product(*alternatives,[False,True]):
        opened = {s:o for s,o in (("H0",h),("L0",l)) if o}
        plan = dict(input_hash=digest(d), open=opened,
                    assignments=reference["assignments"] if participate else {"U0-0":{}})
        check = audit(d,plan)
        if not check["valid"]:
            continue
        k = check["K"]
        edits = int(h!="original")+int(l!="original")
        candidates.append([0,k,k,-edits,0 if k else -len(opened)])
    for label,ceiling in (("unrestricted",2),("capped",context["ceiling"])):
        best = max((v for v in candidates if -v[3]<=ceiling),default=None)
        if best is None:
            assert got[label] is None and bounds[label] is None
        else:
            assert got[label]["score"] == best == bounds[label]["score"]
            verify_choice(context,got[label],capped=label=="capped")


@pytest.mark.parametrize("event",["lab_closure","instructor_absence","travel_delay","building_closure",
                                   "section_cancelled","demand_surge","compound"])
def test_tiny_pairing_and_independent_counts(event):
    source = trial(event)
    first = digest(source)
    for arm in arms(source[2]):
        state = prepare(source,arm)
        limits = upper(state)
        winners = optimize(state)
        for tag in ("unrestricted","capped","require_entrants","capped_entrants"):
            item = winners[tag]
            if item is None:
                assert limits[tag] is None
                assert tag.endswith("entrants") or state["ceiling"] < limits["required_edits"]
            else:
                audit_,metrics = verify_choice(state,item,capped=tag.startswith("capped"))
                assert item["score"]==limits[tag]["score"]
                assert audit_["K"]==limits[tag]["total"]
                assert metrics["newly_unserved"]==0 and metrics["pass_95"] is None
    assert first==digest(source)


def test_travel_can_require_changes_without_serving_a_single_person():
    state = prepare(trial("travel_delay","light"),Arm("case"))
    winners = optimize(state)
    assert state["ceiling"]==0 and winners["capped"] is None
    assert upper(state)["required_edits"]==2
    assert "teacher_travel" in {e["code"] for e in state["diagnostic"]["errors"]}
    broken = deepcopy(winners["unrestricted"])
    broken["plan"]["open"] = state["normal"]["open"].copy()
    with pytest.raises(ValueError,match="teacher_travel"):
        verify_choice(state,broken,capped=False)


def test_future_only_and_no_credit_for_retroactive_enrollment():
    source = trial("demand_surge","heavy")
    initial = prepare(source,Arm("case"))
    late = prepare(source,Arm("case","pair",2))
    assert initial["affected"]==late["affected"]==set()
    assert initial["changed"]["history"]["delivered"]==late["changed"]["history"]["delivered"]
    for item in ["students","teachers","travel","rooms","courses"]:
        assert initial["changed"][item] == late["changed"][item]
    base = optimize(initial)["unrestricted"]
    improved = optimize(late)["unrestricted"]
    _, old = verify_choice(initial,base,capped=False)
    _, new = verify_choice(late,improved,capped=False)
    assert old["new_K"]==0 and old["recovery"] is None
    assert new["new_K"]==new["new_N"]==1 and new["additional_duty_minutes"]==240
    assert new["extra_room_meetings"]==4 and len(new["additional_opened"])==2
    wrong = deepcopy(base)
    uid, = initial["entrants"]
    wrong["plan"]["assignments"][uid]=base["plan"]["assignments"]["U0-0"]
    assert "retroactive_enrollment" in {r["code"] for r in audit(initial["changed"],wrong["plan"])["errors"]}
    with pytest.raises(ValueError,match="eligibility"):
        verify_choice(initial,wrong,capped=False)
    wrong = deepcopy(improved)
    wrong["plan"]["assignments"]["U0-0"]=improved["plan"]["assignments"][uid]
    with pytest.raises(ValueError,match="eligibility"):
        verify_choice(late,wrong,capped=False)
    wrong = deepcopy(improved)
    wrong["score"][2]+=1
    with pytest.raises(ValueError,match="counts"):
        verify_choice(late,wrong,capped=False)
    welfare = individual_loads(late,improved,baseline_welfare(late))
    assert welfare["student"]["common"]==6
    assert welfare["instructor"]["common"]==3
    assert welfare["instructor"]["matched"]["peak"]["higher"]>=1

def test_independent_timed_receipt_and_replay():
    from .experiment import TIME_NS, timed, verify_slot
    source = trial("compound","heavy")
    arm = Arm("case","pair",1)
    response = timed(source,arm)
    assert response["error"] is None and response["pass_95"] is None
    verify_slot(response,arm,source,recalculate=True)
    tampered = deepcopy(response)
    tampered["response"]["proposed"]["unrestricted"]["score"][2] += 1
    with pytest.raises(ValueError,match="Damaged"):
        verify_slot(tampered,arm,source)
    late = deepcopy(response)
    late["checking_delivery_ns"] += TIME_NS
    late["elapsed_ns"] += TIME_NS
    late["within_budget"] = False
    verify_slot(late,arm,source)
    with pytest.raises(ValueError,match="deadline"):
        verify_slot(dict(late,within_budget=True),arm,source)


def test_resume_keeps_the_interrupted_record(tmp_path, monkeypatch):
    from . import experiment
    from ..campus.runner import save
    source = trial("lab_closure")
    monkeypatch.setattr(experiment, "published", lambda:source)
    scopes = list(arms(source[2]))
    save(tmp_path/"registry.json", dict(registration=experiment.seal(scopes)))
    save(tmp_path/"000.started", {"name":scopes[0].name})
    def must_not_recover(*args):
        raise AssertionError("Second trial attempted")
    monkeypatch.setattr(experiment, "timed", must_not_recover)
    record = experiment.run(tmp_path)
    assert record["results"][0]["error"] == "interrupted"
    path = tmp_path/"package.json"
    save(path,experiment.compress(record))
    assert experiment.open_archive(path, full=True) == record
