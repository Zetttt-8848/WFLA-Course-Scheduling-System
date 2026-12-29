"""Hand-checked multi-teacher exchanges with fixed rosters and explicit person-level limits."""
from copy import deepcopy

import pytest

from ..campus import fixtures as f, metrics, rest
from ..campus.audit import audit
from ..campus.protocol import digest
from ..campus.schema import Invalid
from . import calendar_comfort as method, calendar_comfort_audit as verify
from .new_offerings import without_hints


def exchange(mode="cross"):
    if mode == "secondary":
        ids, load = "ABC", [("A", "T", "M1", 5), ("B", "U", "M2", 5), ("C", "V", "T1", 1)]
        people = [f.person("P", "ABC")]
    elif mode == "harm":
        ids = "ABCEG"
        load = [("A", "T", "M1", 5), ("B", "U", "M2", 5), ("C", "V", "T1", 1),
                ("E", "W", "M1", 1), ("G", "X", "T1", 5)]
        people = [f.person("P" + str(i), "ABC") for i in range(24)] + [f.person("Other", "EBG")]
    else:
        ids = "ABCEFG"
        load = [("A", "T", "M1", 5), ("B", "T", "M2", 5), ("C", "T", "T1", 1),
                ("E", "U", "M1", 5), ("F", "U", "M2", 5), ("G", "U", "T1", 1)]
        people = [f.person("P", "ABC"), f.person("Q", "EFG")]
    doc = f.system("protected-" + mode, len(people))
    doc["patterns"]["T2"] = [f.slot("T", "10:00", "11:00")]
    doc.update(teachers=[f.staff(k, list(ids)) for k in sorted({x[1] for x in load})],
               rooms=[f.building("Room1"), f.building("Room2")], courses=[f.course(k) for k in ids],
               students=people, published={})
    for key, teacher, slot, effort in load:
        room = "Room1" if key in "ABC" else "Room2"
        appointments = [f.option("old", slot, room, teacher, len(people))]
        if key in ("B", "F"):
            assigned = "U" if key == "B" else "T"
            room = "Room2" if room == "Room1" else "Room1"
            appointments.append(f.option("new", "T2", room, assigned, len(people)))
        sec = f.section("S-" + key, key, appointments, intensity=effort)
        doc["sections"].append(sec)
        doc["published"][sec["id"]] = "old"
    if mode == "locked":
        doc["sections"][1]["locked"] = "old"
    if mode == "partial":
        people[1]["incomplete"] = True
    if mode == "unknown":
        doc["sections"][1]["grading_minutes"] = 20
        for s in doc["sections"]:
            if s["course"] in "AC":
                s["grading_minutes"] = 15
            if "grading_minutes" in s:
                s["workload_source"] = "Synthetic unit test"
    blind = without_hints(doc)
    awards = {p["id"]: {r["id"]: [dict(course=r["courses"][0], sections=["S-" + r["courses"][0]])]
                       for r in p["requests"]} if not p.get("incomplete") else {} for p in people}
    plan = dict(input_hash=digest(blind), assignments=awards, open=doc["published"])
    checked = audit(blind, plan)
    assert checked["valid"], checked["errors"]
    loads = metrics.measure(blind, checked, daily=True)
    return doc, blind, plan, checked, loads


def run(mode, seconds=10):
    doc, blind, plan, checked, loads = exchange(mode)
    results = method.solve(blind, plan, checked, loads, seconds=seconds)
    assert verify.independent_walk(blind, plan, checked, loads, results)
    for key, entry in results["winners"].items():
        outcome, after = verify.winner(doc, blind, plan, checked, loads, entry)
        assert entry["objective"] == method.encoded(verify._rank(
            after, entry["primary"], outcome["physical"]["sections"]["different_ids"], method.WEIGHTS[key]))
        assert outcome["K"] == checked["K"] and outcome["pass_95"] is None
        assert all(v["day_counts"]["improved_and_worse"] <= v["day_counts"]["common"]
                   for v in outcome["roles"].values())
    return results, outcome


def test_two_teachers_must_exchange_to_lower_both_peaks():
    results, outcome = run("cross")
    assert results["proof"]["categories"]["teaching_count"] == 2
    assert results["proof"]["categories"]["protected"] == 2 and results["proof"]["primary"] == 1
    assert outcome["primary"] and outcome["physical"]["sections"]["physical"]["unique"] == 2
    assert outcome["physical"]["faculty"]["changes"]["unique"] == 2
    changes = outcome["physical"]["sections"]["physical"]["counts"]
    assert changes["team"] == changes["clock"] == changes["room"] == 2
    for role in method.ROLES:
        peak = outcome["roles"][role]["population"]["peak"]
        assert peak["before"]["p95"] == 600 and peak["after"]["p95"] == 360
        assert outcome["roles"][role]["day_counts"]["worse_only"] > 0


def test_lock_incomplete_unknown_and_secondary():
    locked, _ = run("locked")
    assert locked["domain"] == 2 and locked["proof"]["categories"]["protected"] == 1
    _, partial = run("partial")
    assert partial["N"] == 2 and partial["K"] == 1
    unknown, _ = run("unknown")
    assert unknown["proof"]["categories"]["personal_loss"] == 1
    _, improved = run("secondary")
    assert not improved["primary"] and improved["roles"]["student"]["population"]["peak"]["improved"] == 1


def test_reject_hidden_personal_harm():
    _, blind, plan, checked, loads = exchange("harm")
    changed = dict(plan, open={**plan["open"], "S-B": "new"})
    revised = audit(blind, changed)
    assert revised["valid"]
    after = metrics.measure(blind, revised, daily=True)
    assert after["student"]["all"]["peak"]["p95"] < loads["student"]["all"]["peak"]["p95"]
    assert ("student", "Other", "peak") in set(rest.losses(loads, after))
    result, _ = run("harm")
    assert result["proof"]["categories"]["personal_loss"] == 1
    assert all(v["index"] == 0 for v in result["winners"].values())


def test_missing_timeout_identity_and_certificate_integrity():
    doc, blind, plan, checked, before = exchange("cross")
    slow, _ = run("cross", seconds=0)
    assert slow["status"] == "timeout" and slow["proof"]["examined"] == 0
    assert method.solve(doc, None, None, None, seconds=10)["status"] == "missing"
    record, _ = run("cross")
    edited = deepcopy(record)
    edited["winners"]["equal"]["index"] = 1
    with pytest.raises(Invalid):
        verify.independent_walk(blind, plan, checked, before, edited)
    changed = deepcopy(plan)
    changed["assignments"]["Q"] = {}
    with pytest.raises(Invalid):
        verify.winner(doc, blind, changed, checked, before, record["winners"]["student"])


def test_exact_per_person_weighting():
    # Signs must reverse when two alternatives exchange the same role-specific improvement.
    _, _, _, _, prior = exchange("cross")
    one, other = deepcopy(prior), deepcopy(prior)
    for data, role in ((one, "student"), (other, "instructor")):
        for row in data[role]["people"].values():
            row["peak"] -= 10
        data[role]["all"] = metrics.summarize(data[role]["people"])
        data[role]["active"] = data[role]["all"]
    a, b = [method.objectives(s, False, 1) for s in (one, other)]
    assert a["equal"] == b["equal"] and a["student"] < b["student"] and a["instructor"] > b["instructor"]
