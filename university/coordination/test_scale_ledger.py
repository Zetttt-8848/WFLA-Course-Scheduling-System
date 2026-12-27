"""Every published school retains its own denominator and no-loss bound."""
from copy import deepcopy

import pytest

from ..campus.schema import Invalid
from .scale_ledger import ARCHIVE, TABLE, read, rows, table, validate


def test_retained_v3_and_matrix():
    packet = read(ARCHIVE)
    assert table(packet) == TABLE.read_text("utf8")
    released = list(rows())
    assert len(released) == 246
    assert len({(r["school_id"], r["scenario_id"], r["run_id"]) for r in released}) == 246
    assert all(r["pass_95"] is None and r["evidence_type"] == "synthetic" for r in released)
    baseline = [r for r in released if not r["coverage"]["equity_counterfactual"]]
    assert len(baseline) == 82
    assert all(not r["coverage"]["v3_losses"] for r in baseline)
    assert all(r["coverage"]["fixed_upper_if_all_v3_preserved"] == r["K"] for r in baseline)


def test_loss_tampering():
    packet = deepcopy(read(ARCHIVE))
    item = next(u for u in packet["units"] if u["prepublication"]["prepublication"]["loss_ids"]["v3"])
    item["prepublication"]["prepublication"]["loss_ids"]["v3"].pop()
    with pytest.raises(Invalid):
        validate(packet)
