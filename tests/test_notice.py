"""The compact notice comparison must reconstruct every outcome and cutoff."""
import json

import pytest

from benchmarks.notice import ROOT, _check_subset, _compare
from benchmarks.school import SUCCESS
from wfla.repair_demo import fixture


def test_notice_outcomes_match_source_and_respect_the_cutoff():
    source = json.loads((ROOT / "school-pairs.json").read_text(encoding="utf-8"))
    notice = json.loads((ROOT / "notice.json").read_text(encoding="utf-8"))
    data, result = fixture()
    starts = {e["id"]: e["start"] for e in result["lessons"]}
    stride = data["config"]["periods_per_day"]
    rows = [r.copy() for r in source["rows"]]
    for i, one, many in notice["deltas"]:
        if one is not None:
            rows[i][2] = one
        if many is not None:
            rows[i][3] = many
    assert _compare(source, rows, starts, stride) == notice
    for key, _, direct, linked in rows:
        for outcome in (direct, linked):
            if outcome[0] not in SUCCESS:
                continue
            moves = outcome[5]
            assert len(moves) == outcome[2]
            assert key in {m[0] for m in moves}
            for identity, target, _ in moves:
                assert starts[identity] >= starts[key] and target >= starts[key]
                assert starts[identity] // stride == target // stride == starts[key] // stride
    first = notice["linked_by_period"]["1"]
    assert first["advance"] == first["at_start"]
    last = notice["linked_by_period"][str(stride)]
    assert last["teacher_at_start"] == 0


def test_narrowing_scope_cannot_improve_proven_optimum_or_recover_infeasibility():
    with pytest.raises(RuntimeError):
        _check_subset(["INFEASIBLE"], ["FEASIBLE", 1, 1, 10, 1])
    with pytest.raises(RuntimeError):
        _check_subset(["OPTIMAL", 2, 2, 15, 3], ["OPTIMAL", 1, 1, 20, 3])
    _check_subset(["UNKNOWN"], ["FEASIBLE", 1, 1, 10, 1])
