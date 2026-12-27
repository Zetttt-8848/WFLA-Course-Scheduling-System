"""Small exhaustive and adversarial checks. No network or individual-level archive required."""
from dataclasses import replace
from itertools import product

import pytest

from . import audit as reviewer
from . import coloring as algo
from . import study


def create(rows, flags=None, scope="joint"):
    flags = flags or ["0"] * len(rows)
    g = algo.build(rows, flags, scope)
    ref = reviewer.rebuild(rows, flags, scope)
    reviewer.reconcile(ref, g)
    return g, ref


@pytest.mark.parametrize("method", algo.FREE)
@pytest.mark.parametrize("rows,needed", [
    ([[0], [2], [5]], 1),
    ([[0,1,2], [1,2], [1,2], [2,3]], 3),
    ([[0,1], [1,2], [0,2]], 3),
    ([[0,1], [1,2], [2,3], [3,4], [4,0]], 3),
])
def test_free_coloring(rows, needed, method):
    g, ref = create(rows)
    colors = algo.unrestricted(g, method)
    stamps = [reviewer.proof(ref, algo.clique(g, k), [1,2,3]) for k in ("degree","enrollment")]
    result, hits = reviewer.audit(ref, colors, needed, proofs=stamps, unrestricted=True)
    assert not any(hits) and result["occupied"] == needed
    assert max(t["size"] for t in stamps) == (2 if g.nodes == 5 else needed)


def test_joint_ablation_keeps_single_edges():
    rows = [[1, 8], [3, 9, 12], [12, 8], [1, 12]]
    flags = ["0", "1", "1", "0"]
    joined, all_ref = create(rows, flags)
    restricted, ref = create(rows, flags, "bracket")
    assert joined.nodes == 5 and restricted.nodes == 3
    assert restricted.baskets == ((0, 1), (0, 2))
    assert reviewer.reconcile(ref, restricted)["singletons"] == 2
    assert sum(all_ref.weight.values()) == 6
    with pytest.raises(ValueError):
        reviewer.reconcile(all_ref, replace(joined, adjacent=((),)*joined.nodes))
    with pytest.raises(ValueError):
        reviewer.reconcile(all_ref, replace(joined, audience=tuple(reversed(joined.audience))))


@pytest.mark.parametrize("bad", [(1,), (0, 2, 0), (False, 1, 0), (1, -1, 0), (1.0, 1, 0), (1, 1, 1, 0)])
def test_tampered_assignment(bad):
    _, ref = create([[1,2], [2,3]])
    with pytest.raises(ValueError):
        reviewer.audit(ref, bad, 2)


def test_tampered_proof_and_audit():
    _, ref = create([[0,1], [1,2]])
    for fake in [(0, 0), (1, 3), (0, 1, 2)]:
        with pytest.raises(ValueError):
            reviewer.proof(ref, fake, [1,2])
    with pytest.raises(ValueError):
        reviewer.audit(ref, (0, 0, 1), 2, unrestricted=True)
    with pytest.raises(ValueError):
        reviewer.audit(ref, (0, 1, 0), 2, prior=(True,))
    with pytest.raises(ValueError):
        create([[0,0], [1]])
    with pytest.raises(ValueError):
        create([[0], []])


def test_people_are_not_pair_counts():
    _, ref = create([[0,1,2,3], [0,2,3], [0,2], [4]])
    a, old = reviewer.audit(ref, (0,0,0,0,1), 2)
    b, now = reviewer.audit(ref, (0,0,1,1,0), 2, prior=old)
    assert (a["totals"]["weighted"], a["totals"]["affected"], a["edges"]) == (10,3,6)
    assert (b["totals"]["weighted"], b["totals"]["affected"], b["edges"]) == (3,2,2)
    assert study.changes(old, now, map(len, ref.people))["any"]["gained"] == 1
    assert b["totals"]["gained"] == 1 and not b["totals"]["lost"]
    assert b["by_level_load"]["0/8+"]["clean_share"] is None


@pytest.mark.parametrize("rows", [
    [[0,1,2,3,4], [1,2], [0,4], [0,1,2], [3]],
    [[0,1], [1,2], [0,2], [2,3], [2,3], [1,3], [0,3]],
    [[0,1,2], [0,1,2], [0,3,4], [1,3], [1,4], [2,3,4], [0,4], [4,5]],
    [[0], [2], [8], [1,4,8], [1,4,8]],
])
def test_proof_and_local_search_by_enumeration(rows):
    g, ref = create(rows)
    checks = [reviewer.proof(ref, algo.clique(g, k), (1,2,3)) for k in ("degree","enrollment")]
    for n in (1,2,3):
        values = {}
        for plan in product(range(n), repeat=g.nodes):
            result, _ = reviewer.audit(ref, plan, n, proofs=checks)
            values[plan] = study.endpoint(result)
            assert result["totals"]["weighted"] >= sum(reviewer.inevitable(len(row), n) for row in rows)
        start = algo.greedy(g, n)
        for method in ("pairs","people"):
            dest, path = algo.improve(g, start, n, method)
            assert path[-1]["changes"] == 0
            def objective(colors):
                return study.objectives(values[colors], method)
            assert objective(dest) <= objective(start)
            assert all(objective(dest) <= objective(dest[:i]+(c,)+dest[i+1:])
                       for i in range(g.nodes) for c in range(n))
            answer, _ = study.execute(g, ref, dict(role="limited", method=method, slots=n))
            assert answer["assignment_digest"] == reviewer.fingerprint(dest)


def test_no_credit_after_deadline(monkeypatch):
    g, ref = create([[0,1,2],[0,1]])
    case = dict(scope="joint", role="free", method="saturation", slots=None)
    moments = iter((0, study.TIME_NS+1))
    monkeypatch.setattr(study, "monotonic_ns", lambda: next(moments))
    delayed = study.measure(g, ref, case)
    assert delayed["error"] is None and not delayed["in_time"]
    study.check(delayed, case)
    for damaged in (dict(delayed, in_time=True), dict(delayed, receipt="x"), dict(delayed, pass_95=True)):
        with pytest.raises(ValueError):
            study.check(damaged, case)


def test_required_grid_and_nonrelease():
    registry = study.registration()
    assert registry["N"] is registry["K"] is registry["pass_95"] is None
    assert len(registry["cases"]) == 72
    assert len({tuple(row.items()) for row in registry["cases"]}) == 72
    g, ref = create([[0,1,2], [0,1], [0,1]])
    for c in study.treatments():
        report, _ = study.execute(g, ref, c)
        assert not {"baskets", "flags", "ids", "nodes", "assignment", "members", "clique"}.intersection(report)
