"""Transfer search and independent replay on tiny synthetic award sets."""
from copy import deepcopy
from itertools import product
from math import inf

import pytest

from ..campus.schema import Invalid
from ..scale.audit import audit, _tables, _peak
from ..scale.intervene import _Counts
from ..scale.model import build
from ..scale.solver import _decode, _overlap, _routes
from .scale_study import budget
from .transfers import choose, search
from .transfer_audit import reconstruct, verify_transfers


def test_exhaustive_donors():
    labels = [(0, 1, 2), (0, 1, 3), (0, 1, 4), (0, 3, 4)]
    target = [2, 2, 2, 2, 2]
    candidates = [([0, 2], {0, 1}), ([1], {0, 1, 3})]
    for counts in product((1, 2, 3), repeat=5):
        before = [max(0, t - k) for t, k in zip(target, counts, strict=True)]
        for allowed in product((False, True), repeat=3):
            values = []
            for i in range(3):
                if not allowed[i]:
                    continue
                after = [max(0, target[j] - counts[j] + int(j in labels[i]) - int(j in labels[3]))
                         for j in range(5)]
                if any(y > x for x, y in zip(before, after, strict=True)) or after == before:
                    continue
                values.append((after.count(0), -sum(after), -i))
            expected = -max(values)[2] if values else None
            assert choose(allowed, 3, labels, counts, target, candidates, inf) == expected


@pytest.fixture(scope="module")
def small():
    d = build("caltech.edu")
    d["school_id"] = "transfer-test.example"
    p = dict(stage="first_time", year=1, duration=4, pace="regular", band=0,
             blocked=None, ready=True, preferred=0, alternate=True, credits=10)
    d["students"] = [dict(p, id=i + 1, majors=["A" if i < 20 else "B"]) for i in range(21)]
    allowed = _routes(d, (0, None, True, 0, True), _overlap(d))
    when = _tables(d)[0]
    route = min(allowed, key=lambda r: _peak(d, when, r))
    opened = {k: (19 + d["pools"][k]["seats"]) // d["pools"][k]["seats"] for k in route}
    plan = _decode(d, [(list(range(1, 21)), [(route, 20)])], opened, _Counts(), 1)
    review = audit(d, plan)
    assert review["valid"] and review["K"] == 20
    return d, plan, review


def test_unpublished_transfer(small):
    d, plan, review = small
    protected = [False] * 21
    stats = search(d, plan, review, protected)
    assert stats["pairs"] == [[1, 21]]
    new = reconstruct(plan, stats["pairs"], protected)
    checked = verify_transfers(d, plan, {"original": plan}, review, stats["pairs"], protected, new)
    assert checked["changes"]["original"]["lost"] == [1]
    assert checked["changes"]["v3"]["gained"] == [21]
    assert checked["fairness"]["below"] == 0
    assert checked["pass_95"] is None


def test_all_preserved(small):
    d, plan, review = small
    protected = [bool(x) for x in plan["assignments"]]
    assert not search(d, plan, review, protected)["pairs"]
    with pytest.raises(Invalid):
        reconstruct(plan, [[1, 21]], protected)
    with pytest.raises(Invalid):
        reconstruct(plan, [[1, 21], [2, 21]], [False] * 21)
    with pytest.raises(Invalid):
        reconstruct(plan, [[False, 21]], [False] * 21)


def test_underlying_ledger_changed(small):
    d, plan, review = small
    bad = deepcopy(plan)
    bad["sections"][0]["teacher"] = "new"
    with pytest.raises(Invalid):
        verify_transfers(d, plan, {}, review, [], [False] * 21, bad)
    with pytest.raises(Invalid):
        budget({"search_s": -1, "passes": 1}, {"total_s": 2, "peak_mib": 110})
    assert search(d, plan, review, [False] * 21, seconds=0)["timed_out"]
