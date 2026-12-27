"""One-call ownership, tamper detection and field-complete raw comparisons."""
from copy import deepcopy

import pytest

from ..campus import audit, schema
from . import online, placement_cases, readonly, readonly_cases, readonly_trial


def test_dictionary_keys_are_local_strong_and_read_only():
    a = {i: i for i in range(40)}
    b = dict(a)
    cache = readonly.ReadOnce()
    assert cache(a) is cache(a)
    assert cache(a) is not cache(b)
    assert cache([1, 1, 2]) == {1, 2}
    assert type(cache()) is set and isinstance(cache(a), frozenset)
    assert cache.finish()["indices"] == 2
    with pytest.raises(readonly.IntegrityError):
        cache(a)
    assert readonly_cases.controls() == ["source", "different key", "extra key", "reuse"]


def test_unchanged_functions_and_all_fields():
    start = (audit.audit, audit._replay, schema._validate, schema.validate, online.repair)
    for name, d, plan, m, affected in readonly_cases.fixtures():
        if name in ("valid", "incomplete package", "projected", "invalid attendance", "withdrawals", "restored"):
            expected = audit.audit(d, plan, m, affected)
            observed, stats = readonly.check(d, plan, m, affected)
            assert expected == observed
            assert stats["input_in"] == stats["input_out"]
            assert stats["source_in"] == stats["source_out"] == readonly.source_hash()
            assert not hasattr(schema, "set")
            assert start == (audit.audit, audit._replay, schema._validate, schema.validate, online.repair)


def test_local_fields_cannot_replace_the_original_audit():
    d, p = placement_cases.system(400)
    e = placement_cases.incident(d, p, 1)
    prepared = online.prepare(d, p, e["cutoff"])
    attempt, cache = readonly.repair(prepared, e)
    changed, displaced, affected, candidate, checked, _ = attempt
    report = readonly_trial.online_review.effects(changed, p, affected, displaced, candidate, checked)
    receipt = readonly_trial.online_review.serialize(candidate, report)
    bad = deepcopy(checked)
    bad["groups"][0]["rate"] = 0.5
    evidence, _ = readonly_trial.cold(d, p, e, candidate, bad, report, receipt, cache)
    assert not evidence["fields_equal"] and evidence["differing_fields"] == ["groups"]
    assert not evidence["verified"] and evidence["original_valid"]
    score = readonly_trial.score(p, e, report, evidence, {"total_s": 0.1}, 1.0)
    assert score["K"] is None and score["pass_95"] is None
    assert not score["local_service"] and score["recovered_by_deadline"] == 0


def test_full_unregistered_fixture_receipt():
    observed = readonly_trial.measure(400, 1)
    d, p = placement_cases.system(400)
    assert observed["evidence"]["verified"] and observed["result"]["K"] == 400
    readonly_trial.replay_case(d, p, observed)
    bad = deepcopy(observed)
    bad["indices"]["hits"] += 1
    with pytest.raises(schema.Invalid):
        readonly_trial.replay_case(d, p, bad)
