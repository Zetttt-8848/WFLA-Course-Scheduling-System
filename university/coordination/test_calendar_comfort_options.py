"""Adversarial checks for a common legal menu and three genuinely competing optima."""
from copy import deepcopy

import pytest

from ..campus import fixtures as f, metrics
from ..campus.audit import audit
from ..campus.protocol import digest
from ..campus.schema import Invalid
from . import calendar_comfort as method, calendar_comfort_audit as verification
from .new_offerings import without_hints
from .test_calendar_comfort import exchange


def menu():
    # P has a light Tuesday, T a light Wednesday. Both currently have a heavy Monday.
    doc = f.system("weight-options", 1)
    doc["patterns"].update(T2=[f.slot("T", "10:00", "11:00")], W2=[f.slot("W", "10:00", "11:00")])
    doc.update(students=[f.person("P", "ABCD")], rooms=[f.building("R"), f.building("S")],
               teachers=[f.staff("T", list("ABEF")), f.staff("U", list("CD"))],
               courses=[f.course(k) for k in "ABCDEF"], published={k: "old" for k in "ABCDEF"})
    for key, period, room, teacher, load in [("A", "M1", "R", "T", 5), ("B", "M2", "R", "T", 5),
            ("C", "T1", "R", "U", 1), ("D", "W1", "R", "U", 5), ("E", "T1", "S", "T", 5),
            ("F", "W1", "S", "T", 1)]:
        options = [f.option("old", period, room, teacher, 1)]
        if key == "B":
            options.extend([f.option("wed", "W2", room, teacher, 1), f.option("tue", "T2", room, teacher, 1),
                            f.option("different-seats", "T2", room, teacher, 2)])
        doc["sections"].append(f.section(key, key, options, intensity=load))
    blind = without_hints(doc)
    awards = {"P": {"R" + str(i+1): [dict(course=k, sections=[k])] for i, k in enumerate("ABCD")}}
    plan = dict(input_hash=digest(blind), open=doc["published"], assignments=awards)
    checked = audit(blind, plan)
    assert checked["valid"], checked["errors"]
    return doc, blind, plan, checked, metrics.measure(blind, checked, daily=True)


def test_weights_choose_different_noncompensating_winners_on_one_real_menu():
    doc, blind, plan, checked, before = menu()
    result = method.solve(blind, plan, checked, before, seconds=10)
    assert result["status"] == "complete" and result["domain"] == 3
    assert result["proof"]["categories"]["protected"] == 3
    assert result["proof"]["primary"] == 0
    assert verification.independent_walk(blind, plan, checked, before, result)
    for name, day in [("student", "tue"), ("instructor", "wed"), ("equal", "tue")]:
        row = result["winners"][name]
        assert row["open"]["B"] == day
        verified, after = verification.winner(doc, blind, plan, checked, before, row)
        assert verified["K"] == 1 and not verified["hard_violations"] and not verified["primary"]
        assert [after[k]["all"]["peak"]["p95"] for k in method.ROLES] == (
            [360, 600] if day == "tue" else [600, 360])


def test_budget_only_counts_checked_prefix_and_known_incumbent():
    doc, blind, plan, checked, before = menu()
    times = iter([0, 1, 2, 3, 4, 5, 10, 11])
    result = method.solve(blind, plan, checked, before, seconds=10, clock=lambda: next(times))
    assert result["status"] == "timeout"
    assert result["proof"]["examined"] == 2 and result["domain"] == 3
    assert all(row["open"]["B"] == "tue" for row in result["winners"].values())
    assert verification.independent_walk(blind, plan, checked, before, result)
    result["status"] = "complete"
    with pytest.raises(Invalid):
        verification.independent_walk(blind, plan, checked, before, result)


def test_unsupported_domain_keeps_the_full_count_instead_of_truncation():
    doc, blind, plan, checked, before = menu()
    for section in blind["sections"]:
        same, = [choice for choice in section["options"] if choice["id"] == "old"]
        for i in range(6):
            section["options"].append(dict(same, id="other-" + str(i)))
    plan["input_hash"] = digest(blind)
    source = audit(blind, plan)
    assert source["valid"]
    result = method.solve(blind, plan, source, before, seconds=10)
    assert result["domain"] == 7**5*9 > method.MAX_DOMAIN
    assert result["status"] == "unsupported" and result["winners"] is result["proof"] is None


def test_unmeasured_preparation_stays_unknown_and_neutral_attendance_stays_fixed():
    _, _, _, _, old = exchange()
    for role, key, value in [("instructor", "prep_window_min", 0), ("instructor", "grading_minutes", 0),
                             ("student", "preference_rate", 1.0), ("student", "homework_minutes", 0),
                             ("student", "days", 1)]:
        new = deepcopy(old)
        person = next(iter(new[role]["people"].values()))
        assert person[key] != value
        person[key] = value
        assert not method.protected(old, new)
        assert not verification.safe(old, new)


def test_reallocated_minutes_fail_person_level_contact_even_when_staff_totals_match():
    doc = f.system("contacts", 2)
    doc["patterns"].update(short=[f.slot("T", "09:00", "09:30")], long=[f.slot("T", "09:30", "11:00")])
    doc.update(teachers=[f.staff("T", ["A", "B"])], students=[f.person("P", "A"), f.person("Q", "B")],
               rooms=[f.building("R")], courses=[f.course("A"), f.course("B")],
               sections=[f.section("A", "A", [f.option("old", "M1", "R", "T", 1),
                                               f.option("new", "short", "R", "T", 1)]),
                         f.section("B", "B", [f.option("old", "M2", "R", "T", 1),
                                               f.option("new", "long", "R", "T", 1),
                                               f.option("clash", "M1", "R", "T", 1)])])
    blind = without_hints(doc)
    awards = {uid: {"R1": [dict(course=s, sections=[s])]} for uid, s in zip("PQ", "AB")}
    plan = dict(input_hash=digest(blind), open={"A": "old", "B": "old"}, assignments=awards)
    old = audit(blind, plan)
    loads = metrics.measure(blind, old, daily=True)
    result = method.solve(blind, plan, old, loads, seconds=10)
    assert result["domain"] == result["proof"]["examined"] == 6
    assert result["proof"]["categories"] == dict(teaching_count=0, teaching_contact=3, student_contact=1,
                                                  hard=1, personal_loss=0, protected=1)
    explanations = verification.independent_walk(blind, plan, old, loads, result, explain=True)
    assert explanations["hard"] and all(value == 1 for value in explanations["hard"].values())
    assert not explanations["personal"]
