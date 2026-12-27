"""Unit checks only. None of the eight timed subjects are executed by this file."""
from copy import deepcopy

import pytest

from ..campus.disrupt import design
from ..campus.protocol import digest
from ..campus.schema import Invalid
from . import online, online_review
from .fixtures import recovery_system
from .online_study import decode, delta
from .placement_cases import incident, system


@pytest.fixture(scope="module")
def prepared():
    d, plan = system(400)
    event = incident(d, plan, 1)
    ready = online.prepare(d, plan, event["cutoff"])
    return d, plan, event, ready


def test_indexed_exact_single_appointment_repair(prepared):
    d, plan, event, ready = prepared
    initial = digest((d, plan, ready.instance.raw))
    changed, displaced, affected, candidate, review, log = online.repair(ready, event)
    assert log["status"] == "OPTIMAL" and review["valid"] and review["K"] == 400
    report = online_review.effects(changed, plan, affected, displaced, candidate, review)
    assert len(report["affected"]) == len(report["recovered"]) == 150
    assert len(report["changed_sections"]) == 2 and report["intact_lost"] == []
    receipt = online_review.serialize(candidate, report)
    restored = decode(plan, delta(plan, candidate, report))
    proof, _ = online_review.verification(d, plan, event, restored, report, receipt)
    assert proof["upper"]["recovery_upper"] == 150
    assert initial == digest((d, plan, ready.instance.raw))
    timely = online_review.score(plan, event, report, proof, {"total_s": 20}, 1)
    late = online_review.score(plan, event, report, proof, {"total_s": 20.00001}, 1)
    assert timely["local_service"] and timely["pass_95"] is None
    assert not late["local_service"] and late["recovered_by_deadline"] == 0
    assert late["recovered_offline"] == 150


def test_external_event_guard(prepared):
    _, _, event, ready = prepared
    for changes in (dict(teachers=["unknown"]), dict(minutes=15), dict(input_hash="invalid"),
                    dict(new_students=[{"id": "nonempty"}]), dict(cutoff="2026-09-20")):
        with pytest.raises(Invalid):
            online.disclose(ready, dict(event, **changes))


def test_missing_prior_and_repeated_change(prepared):
    d, plan, event, _ = prepared
    bad = deepcopy(plan)
    uid = next(iter(bad["assignments"]))
    bad["assignments"][uid] = {}
    with pytest.raises(Invalid):
        online.prepare(d, bad, event["cutoff"])
    with pytest.raises(Invalid):
        decode(plan, dict(input_hash="unused", changed={}, withdrawn=[uid, uid]))


def test_no_late_appointment_reassignment():
    d, plan = recovery_system()
    event = design(d, plan, "lab_closure", "light", cutoff="2026-09-14")
    # This older fixture has a spare room only at a new meeting time.
    ready = online.prepare(d, plan, "2026-09-14")
    changed, displaced, affected, candidate, review, _ = online.repair(ready, event)
    report = online_review.effects(changed, plan, affected, displaced, candidate, review)
    assert len(report["affected"]) == 10 and not report["recovered"]
    assert report["K"] == 90 and not report["intact_lost"]
    assert digest(changed) == candidate["input_hash"]


def test_reject_same_campus_but_different_building():
    d, plan = system(400)
    next(r for r in d["rooms"] if r["id"] == "swing")["building"] = "Studio"
    plan["input_hash"] = digest(d)
    event = incident(d, plan, 1)
    ready = online.prepare(d, plan, event["cutoff"])
    changed, displaced, affected, candidate, review, _ = online.repair(ready, event)
    report = online_review.effects(changed, plan, affected, displaced, candidate, review)
    assert report["K"] == 250 and len(report["unserved"]) == 150
    assert all(x["room"] is None for x in report["changed_sections"])


def test_replay_detects_lost_report_entry(prepared):
    d, plan, event, ready = prepared
    changed, displaced, affected, candidate, review, _ = online.repair(ready, event)
    report = online_review.effects(changed, plan, affected, displaced, candidate, review)
    report["recovered"].pop()
    receipt = online_review.serialize(candidate, report)
    with pytest.raises(Invalid):
        online_review.verification(d, plan, event, candidate, report, receipt)
