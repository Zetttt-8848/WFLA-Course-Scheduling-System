"""Small disjoint, physically coupled, and split-flow scheduling examples."""

from __future__ import annotations

from collections import Counter
from copy import deepcopy
from dataclasses import replace
from time import monotonic

import pytest

from .. import routes
from ..test_follow import toy
from . import audit, catalogue, digest, matching, population, study

A = (0, 0, 60, 0, 0, 1, 270, 0)
B = (1, 0, 60, 0, 0, 1, 270, 0)


def six(k):
    return tuple(k + j for j in range(6))


def base(q, frozen, old, loads):
    # Counts are q retained, 2q still pending, q previous first services, q waiting.
    route = [frozen]*q + [()]*(2*q) + [old]*q + [()]*q
    labels = [0]*q + [None]*(2*q) + [1]*q + [None]*q
    measured = [loads[0]]*q + [None]*(2*q) + [loads[1]]*q + [None]*q
    pending = tuple(range(q, 3*q))
    orig = [0]*(3*q) + [None]*(2*q)
    return population.Case(5*q, q, orig, orig, labels, route, measured, tuple(range(q)), pending,
                           tuple(range(3*q, 4*q)), tuple(range(4*q, 5*q)), 3*q, q, pending)


def graph(q, mode):
    frozen, old, new = six(0), six(10), six(20)
    other = (old[0], *six(30)[1:])
    records = [(frozen, A), (old, A), (new, B)]
    cliques = []
    if mode != "vacant":
        cliques.append([11, 21])
    if mode in {"flexible", "split"}:
        records.append((other, A))
    if mode == "split":
        cliques.append([22, 32])
    groups = [[v] for v in sorted({uid for path, _ in records for uid in path})]
    book = dict(classes=groups, resources=sorted(groups+cliques),
                profiles=[[list(path), list(value)] for path, value in records])
    parent = dict(cert=dict(routes=[dict(metrics=A), dict(metrics=A)]))
    return base(q, frozen, old, [A, A]), book, parent


@pytest.mark.parametrize("mode", ["vacant", "unavoidable", "flexible", "split"])
@pytest.mark.parametrize("quota", [1, 2, 3, 8, 16])
def test_seat_bound_and_matching_against_brute_counts(mode, quota):
    data, book, parent = graph(quota, mode)
    deadline = monotonic() + 20
    a, proof, log = matching.solve(data, book, "locked", data.route, deadline)
    assert audit.verify_price(data, book, "locked", proof) == (quota if mode == "vacant" else 0)
    assert log["cp"] == "NOT_NEEDED"
    b, newproof, search = matching.solve(data, book, "protected", a, deadline)
    actual = audit.find_loads(data, book, b)
    status = audit.counts(parent, data, "protected", b, actual)
    # x is the count of protected people remaining on the original second-slot clock.
    opts = range(quota+1) if mode in ("split", "flexible") else [quota]
    permitted = [y for x in opts for y in range(quota + 1)
                 if (mode == "vacant" or x + y <= quota)
                 and (mode != "split" or (quota-x) + y <= quota)]
    assert status["additional"] == max(permitted) == audit.verify_price(data, book, "protected", newproof)
    assert status["K"] == 2*quota + max(permitted) and not status["newly_unserved"]
    assert status["earlier_unresolved"] == 2*quota
    if mode == "split":
        assert search == dict(cp="OPTIMAL", lp="PRICES_ONLY")
        assert status["changed"] == quota//2
        assert newproof["old_floor"] == newproof["new_floor"] == 2
        assert newproof["stock"] == 3*quota
    if mode == "unavoidable":
        assert newproof["upper"] == 0 and search["cp"] == "NOT_NEEDED"


def test_truncated_optimization_falls_back_with_incomplete_bound():
    data, book, _ = graph(2, "split")
    candidate, proof, log = matching.solve(data, book, "protected", data.route, monotonic()-2)
    assert candidate == data.route and proof["upper"] == 2
    assert log == {"cp": "TIMEOUT", "lp": "TIMEOUT"}


def test_capacity_person_and_price_tampering():
    data, book, parent = graph(2, "unavoidable")
    selected, proof, _ = matching.solve(data, book, "protected", data.route, monotonic()+5)
    for key, replacement in [("prices", []), ("stock", 999), ("old_floor", 0), ("upper", 1),
                             ("prices", [[2, -1]]), ("prices", [[3, 1], [3, 1]])]:
        with pytest.raises(ValueError):
            audit.verify_price(data, book, "protected", {**proof, key: replacement})
    overloaded = list(selected)
    overloaded[-1] = six(20)
    with pytest.raises(ValueError, match="ceiling"):
        audit.find_loads(data, book, overloaded)
    for victim in (data.permanent[0], data.supplied[0]):
        missing = list(selected)
        missing[victim] = ()
        with pytest.raises(ValueError):
            audit.counts(parent, data, "protected", missing, audit.find_loads(data, book, missing))
    damaged = list(data.before)
    damaged[data.supplied[0]] = B
    with pytest.raises(ValueError, match="ceiling"):
        audit.counts(parent, data, "protected", selected, damaged)
    for position in (data.pending[0], data.wait[1]):
        skipped = list(selected)
        skipped[position] = six(20)
        with pytest.raises(ValueError):
            audit.counts(parent, data, "protected", skipped, [A if r else None for r in skipped])


def test_clock_substitution_uses_remaining_number_variant():
    data, book, _ = graph(2, "unavoidable")
    next(row for row in book["classes"] if row == [21]).append(41)
    book["resources"].append([41])
    chosen, proof, _ = matching.solve(data, book, "locked", data.route, monotonic()+5)
    assert chosen[-1][1] == chosen[-2][1] == 41 and proof["upper"] == 2
    assert audit.verify_price(data, book, "locked", proof) == 2


def mock_panel(monkeypatch):
    monkeypatch.setattr(routes, "peak_mib", lambda: 10.0)
    obj, _ = toy()
    audit_ = obj.audit
    for uid, calendar in audit_.time.items():
        for day, items in calendar.items():
            calendar[day] = [(a, a+45, loc, room) for a, _, loc, room in items]
        course = obj.study.options[uid]
        obj.study.options[uid] = replace(course, periods=tuple(replace(m, end=m.start+45) for m in course.periods))
    obj.floor = audit_.daily_certificate()["peak_lower"]
    assert obj.floor == 270
    audit_._loads.clear()
    book = catalogue.compile_menu(obj, monotonic()+20)
    rows = []
    for path in obj.template[:2]:
        rows.append(dict(keys=[obj.index[k] for k in path], metrics=tuple(
            audit_.test_number_set(path)[name] for name in catalogue.KEYS)))
    groups = [[obj.index[k] for k in g] for g in obj.groups]
    lookup = {v: i for i, group in enumerate(groups) for v in group}
    histogram = Counter((lookup[heads[0]], tuple(score)) for heads, score in book["profiles"])
    parent = dict(cert=dict(routes=rows, principal=groups, number_count=len(obj.index)),
                  evidence=dict(restricted_profiles=[3, 3, 3], listed=[], restricted_hash=digest(sorted(histogram.items()))))
    data = base(2, tuple(rows[0]["keys"]), tuple(rows[1]["keys"]), [r["metrics"] for r in rows])
    return obj, parent, book, data


def test_complete_clocks_and_full_dated_witness(monkeypatch):
    obj, parent, book, data = mock_panel(monkeypatch)
    assert catalogue.check_source(obj, parent, book)
    assert catalogue.check_portable(book, parent)
    assert len(book["profiles"]) == 9
    record = study.attempt(obj, parent, book, data)
    assert audit.check_entry(parent, data, record, book)
    assert record["trials"]["locked"]["upper"] == record["trials"]["protected"]["counts"]["additional"] == 2
    for kind in ("classes", "resources", "profiles"):
        forged = deepcopy(book)
        forged[kind].pop()
        with pytest.raises((ValueError, KeyError)):
            catalogue.check_portable(forged, parent)
    for field, new in (("headroom", 1), ("N", 20), ("q", 0)):
        with pytest.raises(ValueError):
            audit.check_entry(parent, data, {**record, field: new}, book)
    for field, new in (("max_pool_use", 8), ("credit_total", 1), ("hard_violations", 1), ("assignment_hash", "x")):
        changed = deepcopy(record)
        changed["trials"]["locked"]["audit"][field] = new
        with pytest.raises(ValueError):
            audit.check_entry(parent, data, changed, book)


def test_already_tight_cells_still_checked(monkeypatch):
    obj, parent, book, data = mock_panel(monkeypatch)
    tight = replace(data, wait=(), n=8, route=data.route[:8], before=data.before[:8], additional=0)
    entry = study.attempt(obj, parent, None, tight)
    assert all(v["upper"] == 0 and v["proof"] is None and not v["edits"] for v in entry["trials"].values())
    assert audit.check_entry(parent, tight, entry, None)


def test_raw_physical_alias_edges_come_from_interval_sweep(monkeypatch):
    obj, _, book, _ = mock_panel(monkeypatch)
    x, y = obj.template[0][-1], obj.template[1][-1]
    obj.audit.time[y] = deepcopy(obj.audit.time[x])
    identifiers = sorted((obj.index[x], obj.index[y]))
    assert identifiers in catalogue.resource_sweep(obj, set(identifiers))


def test_no_second_attempt_after_unverified_panel(monkeypatch, tmp_path):
    previous = {"key": ["example", "sample", 1]}
    calls = []

    def example(*_):
        calls.append(True)
        if len(calls) == 1:
            raise TimeoutError("Synthetic timeout")
        return {"elapsed": 0.25, "peak_mib": 10, "key": previous["key"]}

    monkeypatch.setattr(study.history, "source_files", lambda _: None)
    monkeypatch.setattr(study, "reference", lambda: [(None, None, previous)] * 2)
    monkeypatch.setattr(study, "validate", lambda *_: True)
    monkeypatch.setattr(study, "panel", example)
    for _ in range(2):
        with pytest.raises(ValueError, match="Missing verified"):
            study.run(tmp_path, (), "b"*40)
    assert len(calls) == 2 and study.checkpoint(tmp_path, 1).exists()
    assert not study.checkpoint(tmp_path, 0).exists()
    assert study.read(study.checkpoint(tmp_path, 0).with_suffix(".failed"))["kind"] == "TimeoutError"
    with pytest.raises(FileNotFoundError):
        study.collect(tmp_path, tmp_path / "partial.json")


def test_losing_an_existing_first_service_never_counts_as_progress():
    data, book, parent = graph(1, "vacant")
    candidate = list(data.route)
    candidate[data.supplied[0]] = ()
    candidate[data.wait[0]] = six(20)
    with pytest.raises(ValueError, match="lost"):
        audit.counts(parent, data, "protected", candidate, audit.find_loads(data, book, candidate))
