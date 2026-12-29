"""Small independent quota enumerations, coverage guards and source-projection fixtures."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import replace
from time import monotonic

import pytest

from ..residual.audit import find_loads
from ..residual.test_residual import A, B, graph, mock_panel, six
from . import audit, flow, study
from .release import rows


def changed(q, can_move=True):
    data, menu, parent = graph(q, "vacant")
    other = [0, *six(30)[1:]]
    menu["classes"] += [[u] for u in other[1:]]
    menu["resources"] = sorted(menu["classes"] + [[1, 21]])
    menu["profiles"].append([other, list(A if can_move else B)])
    return data, menu, parent


@pytest.mark.parametrize("q", [1, 2, 3, 8, 16])
@pytest.mark.parametrize("kind", ["vacant", "unavoidable", "flexible", "split", "mobile"])
def test_mobility_vs_independent_integer_enumeration(q, kind):
    d, menu, pre = changed(q) if kind == "mobile" else graph(q, kind)
    paths, proof, log = flow.run(d, menu, monotonic()+20)
    actual = audit.counts(d, pre, paths, find_loads(d, menu, paths))
    # With both groups under A, the two initial shared CS pools are both needed.
    # Let x be the prior clients still in the first alternative of the affected pool.
    choices = [q] if kind == "unavoidable" else range(q+1)
    allowed = [z for x in choices for z in range(q+1)
               if (kind == "vacant" or x + z <= q)
               and (kind != "split" or q - x + z <= q)]
    assert actual["extra"] == max(allowed) == audit.check(d, menu, proof)
    assert actual["K"] == 2*q+max(allowed) and actual["unresolved"] == 2*q and actual["both"] == q
    assert not actual["newly_unserved"]
    if kind == "mobile":
        assert actual["moved_unaffected"] == q and not actual["moved_first_service"]
    elif kind == "split":
        assert actual["moved_first_service"] == q//2 and log["lp"] == "PRICES_ONLY"
    elif kind == "unavoidable":
        assert paths == d.route


def test_no_gain_when_a_move_increases_a_single_personal_measure():
    d, menu, before = changed(3, can_move=False)
    # A harmful replacement should never be assigned to an incumbent. A request without
    # a previous timetable could use the replacement only if its CS pool were free.
    paths, proof, status = flow.run(d, menu, monotonic()+20)
    assert audit.check(d, menu, proof) == 0 and paths == d.route
    temptation = list(paths)
    temptation[0] = tuple(menu["profiles"][-1][0])
    temptation[d.wait[0]] = six(20)
    with pytest.raises(ValueError, match="ceiling"):
        audit.counts(d, before, temptation, find_loads(d, menu, temptation))


def test_earlier_recovered_people_keep_their_status():
    d, menu, before = changed(2)
    d = replace(d, disrupted=tuple(sorted(d.pending+d.permanent)))
    paths, proof, _ = flow.run(d, menu, monotonic()+20)
    status = audit.counts(d, before, paths, find_loads(d, menu, paths))
    assert status["recovered"] == status["moved_recovered"] == 2 and not status["moved_unaffected"]
    assert status["extra"] == audit.check(d, menu, proof) == 2
    for i in (d.permanent[0], d.supplied[0]):
        bad = list(paths)
        bad[i] = ()
        with pytest.raises(ValueError, match="lost"):
            audit.counts(d, before, bad, find_loads(d, menu, bad))


def test_upper_not_reported_as_a_placement_on_timeout():
    d, menu, _ = changed(8)
    result, proof, status = flow.run(d, menu, monotonic()-1)
    assert status == dict(cp="TIMEOUT", lp="TIMEOUT") and result == d.route
    assert audit.check(d, menu, proof) == 8


def test_prices_rechecked_even_when_solver_returns_optimal():
    d, menu, _ = graph(3, "split")
    _, valid, _ = flow.run(d, menu, monotonic()+20)
    for label, value in (("prices", [[0, -1]]), ("prices", [[0, 1], [0, 1]]), ("stock", 99),
                         ("upper", 0), ("support", []), ("floors", [1, 0, 0])):
        tampered = deepcopy(valid)
        tampered["selected"][label] = value
        with pytest.raises(ValueError):
            audit.check(d, menu, tampered)
    added = deepcopy(valid)
    added["initial"]["prices"] = [[1, 1]]
    with pytest.raises(ValueError):
        audit.check(d, menu, added)


def test_dated_audit_and_public_rows(monkeypatch):
    obj, parent, book, data = mock_panel(monkeypatch)
    expected = dict(affected=4, recovered=0, both=2)
    fixed = dict(menu=book, cells=[dict(trials={"protected": dict(counts=expected)})])
    result = study.trial(obj, data, parent, fixed, 0)
    assert audit.check_cell(data, book, parent, expected, result)
    assert result["analysis"]["extra"] == 2
    source = dict(key=["toy", "sample", 0], preparation_s=0.25, peak_mib=10.0, cells=[result])
    row, = rows(source)
    assert row["pass_95"] is row["instructor_load_p95"] is row["coverage"]["seats_verified"] is None
    assert row["evidence_type"] == "public_simulation" and row["coverage"]["closed"]
    source["peak_mib"] = 1025
    assert not next(rows(source))["coverage"]["closed"]
    for key, invalid in (("q", 7), ("upper", 7), ("headroom", -1), ("elapsed", -2)):
        with pytest.raises(ValueError):
            audit.check_cell(data, book, parent, expected, {**result, key: invalid})


def test_failure_preserves_checkpoint_and_other_cases(monkeypatch, tmp_path):
    key = {"key": ["tiny", "fixture", 1]}
    attempted = []
    def example(*args):
        attempted.append(1)
        if len(attempted) == 1:
            raise TimeoutError("Trial cap")
        return dict(elapsed=0.1, peak_mib=10, key=key["key"])
    monkeypatch.setattr(study.source, "source_files", lambda paths: None)
    monkeypatch.setattr(study, "reference", lambda: [(None, None, None, key)] * 2)
    monkeypatch.setattr(study, "panel", example)
    monkeypatch.setattr(study, "validate", lambda *_: True)
    for _ in range(2):
        with pytest.raises(ValueError, match="Incomplete panels"):
            study.run(tmp_path, (), "e"*40)
    assert len(attempted) == 2 and (tmp_path / "panel-00.failed").is_file()
    assert not (tmp_path / "panel-00.json").exists() and (tmp_path / "panel-01.json").is_file()
    with pytest.raises(FileNotFoundError):
        study.collect(tmp_path, tmp_path / "false.json")
