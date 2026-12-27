"""Physical registration and protection regressions."""
from copy import deepcopy

import pytest

from ..campus.audit import audit
from ..campus.choices import Instance
from ..campus.disrupt import impact
from ..campus.schema import Invalid
from .placement_cases import incident, system
from .placement_oracle import example, exhaustive
from .placements import (METHODS, check_commitments, diagram, execute,
                         incident_protection, public_protection, solve)


def test_course_bundle_oracle():
    assert sum(item["attempted"] for item in exhaustive()) == 800


def test_academic_aliases_preserve_separate_physical_placements():
    instance = Instance(example())
    before = set(instance.placements)
    values = diagram(instance, before, merge=True)
    assert values["academic_options"] < values["eligible_options"]
    assert set(instance.placements) == before
    members = set(instance.equivalents["LEC", "a"])
    assert members == {("LEC", "a"), ("LEC", "b"), ("LEC", "c")}
    assert ("DIS", "f") not in instance.equivalents["DIS", "e"]
    assert ("LEC", "d") not in members


def test_unchanged_release_and_guard():
    d = example()
    baseline = execute(d)
    old = baseline["solver"]["plan"]
    protection = public_protection(d, old, baseline["audit"])
    current = execute(d, scope=protection)
    assert current["commitments"]["placements_changed"] == 0
    changed = deepcopy(old)
    changed["assignments"]["U0"] = {}
    with pytest.raises(Invalid):
        check_commitments(d, changed, protection)
    assert solve(d, method=METHODS[0], seconds=0)["status"] == "UNKNOWN"


def test_synthetic_incident_protects_existing_appointments():
    d, p = system(400)
    assert audit(d, p)["valid"]
    context = impact(d, p, incident(d, p, 1))
    protection = incident_protection(context, p, 6)
    report = execute(context["changed"], scope=protection)
    assert report["summary"]["K"] == 400
    assert len(protection.victims) == 150
    assert report["commitments"]["substitutes"] == 2
    assert report["commitments"]["protected_lost"] == 0
