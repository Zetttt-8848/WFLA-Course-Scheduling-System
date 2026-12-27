"""A 400-person construction outside all four registered experimental sizes."""
from copy import deepcopy
import json

import pytest

from ..campus.audit import audit
from ..campus.metrics import measure
from ..campus.protocol import digest
from ..campus.schema import Invalid
from . import placement_cases as cases, welfare, welfare_audit as check, welfare_study as study


@pytest.fixture(scope="module")
def example():
    d, plan = cases.system(400)
    source = audit(d, plan)
    baseline = measure(d, source, daily=True)
    open_by_variant, bounds, _ = welfare.solve(d, plan, source)
    return d, plan, source, baseline, open_by_variant, bounds


def test_personal_guards_and_counterfactual_harms(example):
    d, plan, initial, before, candidates, proofs = example
    expected = {"protected": (2800, 0, 0, 0, 0), "equal": (0, 700, 2100, 400, 1),
                "student": (0, 2800, 0, 400, 4), "instructor": (350, 0, 2450, 350, 0),
                "cycle": (2800, 0, 0, 0, 0)}
    identities = {role: before[role]["people"] for role in check.ROLES}
    for name, positions in candidates.items():
        revised = dict(plan, open=positions)
        observed, _ = study._score(d, plan, initial, before, name, revised, proofs[name])
        a = observed["people"]["student"]["all"]
        b = observed["people"]["instructor"]["all"]
        assert a["peak"]["p95"] == 480 and b["peak"]["p95"] == 240
        assert not a["homework_minutes"]["n"] and not b["prep_minutes"]["n"]
        assert observed["K"] == 400 and not observed["paired"]["both_primary_improved"]
        assert (a["adjacent_high"]["total"], a["early"]["total"], a["long_gaps"]["total"],
                observed["harm"]["student"]["unique"], observed["harm"]["instructor"]["unique"]) == expected[name]
        study._match(observed, json.loads(json.dumps(observed)), identities)
    assert proofs["protected"]["role"]["student"]["exact_adjacent_floor_people"] == 400


def test_each_unilateral_room_move_clashes(example):
    d, plan, _, _, choices, proofs = example
    assert proofs["cycle"]["individually_blocked"] == 4
    assert audit(d, dict(plan, open=choices["cycle"]))["valid"]
    for sid, current in choices["cycle"].items():
        if current == plan["open"][sid]:
            continue
        changed = dict(plan, open={**plan["open"], sid: current})
        score = audit(d, changed)
        assert not score["valid"] and any(e["code"] == "room_overlap" for e in score["errors"])


def test_decoding_requires_the_original_id_set(example):
    _, _, _, before, _, _ = example
    people = before["student"]["people"]
    packed = check.profiles(people)
    assert check.restore_profiles(packed, people) == people
    with pytest.raises(Invalid):
        check.restore_profiles(packed, [*list(people)[:-1], "different"])


def test_refuse_bound_if_a_better_protected_clock_exists(example):
    doc, prior, *_ = example
    d = deepcopy(doc)
    for pattern in ("H-alt", "H-alt-copy"):
        d["patterns"][pattern][0].update(start="11:00", end="12:00")
    plan = dict(prior, input_hash=digest(d))
    reviewed = audit(d, plan)
    assert reviewed["valid"]
    with pytest.raises(Invalid, match="No proof"):
        welfare.solve(d, plan, reviewed)


def test_refuse_bound_when_eligible_days_change(example):
    doc, prior, *_ = example
    d = deepcopy(doc)
    for pattern in ("H-alt", "H-alt-copy"):
        d["patterns"][pattern][0].update(days="TR")
    plan = dict(prior, input_hash=digest(d))
    reviewed = audit(d, plan)
    assert reviewed["valid"]
    with pytest.raises(Invalid, match="dates"):
        welfare.solve(d, plan, reviewed)


def test_no_assignment_swaps_are_allowed(example):
    d, plan, original, *_ = example
    revised = deepcopy(plan)
    a, b = list(revised["assignments"])[:2]
    ledger = revised["assignments"]
    ledger[a], ledger[b] = ledger[b], ledger[a]
    checked = audit(d, revised)
    assert checked["valid"] and checked["K"] == 400
    with pytest.raises(Invalid, match="Enrollment"):
        check.protect(d, plan, revised, original, checked)
