"""Bound tightness, overlap, deadline and corruption regressions."""
from copy import deepcopy
from itertools import product

import pytest

from ..campus.fixtures import capacity_demo
from ..campus.schema import Invalid
from .aggregation import execute, solve
from .aggregation_study import exhaustive, prove
from .fixtures import unequal
from .projection import bounds


def test_exhaustive_aggregate():
    assert exhaustive()["checked"] == 47


def test_double_major_fallback_preserves_every_membership():
    d = unequal((3, 5), 6, blocked=1)
    d["students"][0]["majors"].append("Also")
    result = execute(d)
    assert result["solver"]["fallback"] == "overlapping_major"
    assert result["audit"]["valid"] and result["summary"]["K"] == 6
    also = [g for g in result["audit"]["groups"] if g["labels"] == ["Also"]]
    assert len(also) == 1 and also[0]["N"] == 1


def test_pattern_cap():
    d = capacity_demo(1, 13)
    for index, person in enumerate(d["students"]):
        person["year"] = str(index + 1)
    result = execute(d)
    assert result["solver"]["fallback"] == "pattern_limit"
    assert result["summary"]["K"] == 1


def test_changed_proof_or_unknown():
    d = unequal((5, 4), 7, 1)
    result = execute(d)
    proof = deepcopy(result["solver"]["attained_bounds"])
    limits = result["solver"]["individual_bounds"]
    prove(d, result["summary"], limits, proof)
    proof["best_floor"] += 1
    with pytest.raises(Invalid):
        prove(d, result["summary"], limits, proof)
    assert solve(d, seconds=0)["status"] == "UNKNOWN"


def test_partition_ceilings_from_all_integer_allocations():
    # Exhaust all two-group denominators and all reachable total K.
    for a, b in product(range(1, 5), repeat=2):
        for h in range(1, a + 1):
            for k in range(h + b + 1):
                rows = [(("major", "A"), a, h), (("major", "B"), b, b)]
                proof = bounds(rows, {"major"}, k)
                possible = [(i, k - i) for i in range(h + 1) if 0 <= k - i <= b]
                objective = min((-min(i * proof.grid // a, j * proof.grid // b),
                                 max(((h - i) * proof.grid + a - 1) // a,
                                     ((b - j) * proof.grid + b - 1) // b))
                                for i, j in possible)
                assert objective == (-proof.floor, proof.gap)


def test_recorded_checkpoint_path_correction():
    """The three completed first attempts are immutable in the issued archive."""
    import json
    from ..campus.protocol import digest
    from .aggregation_study import ARCHIVE, FILES, HERE
    from .study import read

    note = json.loads((HERE / "checkpoint-note.json").read_text("utf8"))
    source = {name: (HERE / name).read_text("utf8") for name in FILES}
    original = source["aggregation_study.py"].replace('"suite-manifest.json"', '"registration.json"')
    original = original.replace('        key = "registration-case" if name == "registration" else name\n'
                                '        path = folder / (key + ".json")',
                                '        path = folder / (name + ".json")')
    source["aggregation_study.py"] = original
    assert digest(source) == note["initial_source_sha256"]
    archive = read(ARCHIVE)
    assert {r["name"]: digest(r) for r in archive["results"][:3]} == note["retained"]
    before = deepcopy(archive["registration"])
    before["source"]["aggregation"] = note["initial_source_sha256"]
    assert digest(before) == note["initial_suite_sha256"]
