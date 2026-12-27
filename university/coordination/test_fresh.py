"""Tiny exhaustive proofs and hostile report changes. No registered benchmark sizes."""
from copy import deepcopy

import pytest

from ..campus.protocol import freeze
from ..campus.schema import Invalid
from . import fresh, fresh_audit, fresh_study, placement_cases, placement_hosts


def test_full_and_conflicting_templates_against_all_candidates():
    samples = fresh_audit.microchecks()
    assert [x["name"] for x in samples] == list(fresh_audit.TINY)
    assert sum(x["trials"] for x in samples) == 408
    for x in samples:
        assert x["pass_95"] is None and x["unrestricted_K"] == x["K"]
        if x["name"] in ("room", "teacher", "both"):
            assert x["restricted_valid"] == 0 and x["template_status"] == "TEMPLATE_INFEASIBLE"


def test_ledger_roundtrip_and_changed_bounds():
    d, _ = placement_cases.system(400)
    manifest = freeze(d, variant="development")
    entry = fresh_study.prepare(d, manifest)
    assert entry["certificate"]["full"] == entry["result"]["K"] == 400
    assert entry["result"]["first_choices"] == 1200
    assert entry["certificate"]["opened"] == 32 and entry["certificate"]["offered"] == 1600
    assert entry["result"]["pass_95"] is None
    fresh_study.replay_case(d, manifest, entry)
    bad = deepcopy(entry)
    bad["certificate"]["offered"] -= 1
    with pytest.raises(Invalid):
        fresh_study.replay_case(d, manifest, bad)
    bad = deepcopy(entry)
    bad["result"]["K"] -= 1
    with pytest.raises(Invalid):
        fresh_study.replay_case(d, manifest, bad)
    bad = deepcopy(entry["environment"])
    bad["os_release"] = "12/user/profile"
    with pytest.raises(Invalid):
        placement_hosts.check_profile(bad)


def test_missing_template_and_ineligible_requests_use_the_global_model():
    d = fresh_audit.miniature("safe")
    del d["published"]
    raw = fresh.execute(d)["solver"]
    assert raw["route"] == "joint" and raw["template"]["status"] == "NO_TEMPLATE"
    d["published"] = {"S-X": "only", "S-Y": "safe"}
    d["students"][0]["requests"][0]["mandatory"] = False
    raw = fresh.execute(d)["solver"]
    assert raw["route"] == "joint" and raw["template"]["status"] == "NOT_FIXED_DEMAND"


def test_tiny_arc_budget_cannot_prove_general_infeasibility():
    d = fresh_audit.miniature("linked")
    raw = fresh.solve(d, max_routes=1)
    assert raw["route"] == "joint" and raw["status"] == "UNKNOWN" and raw["plan"] is None
    assert raw["template"]["status"] == "TEMPLATE_LIMIT"


def test_hard_lock_is_kept_in_joint_fallback():
    d = fresh_audit.miniature("teacher")
    d["sections"][1]["locked"] = "clash"
    solution = fresh.execute(d)
    assert solution["solver"]["route"] == "joint"
    assert solution["solver"]["status"] == "INFEASIBLE"
    assert solution["audit"] is None and solution["summary"]["pass_95"] is None


def test_incidents_and_expansions_have_their_own_workflows():
    d = fresh_audit.miniature("safe")
    for field in ("seat_expansion", "history", "incident"):
        with pytest.raises(Invalid):
            fresh.solve(dict(d, **{field: {}}))
