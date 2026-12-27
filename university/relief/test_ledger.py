"""Check the sealed timing, policy separation and adverse effects."""
from copy import deepcopy
from pathlib import Path

import pytest

from ..campus.schema import Invalid
from ..campus.runner import read, save
from .experiment import open_archive
from .findings import minimum, render, split
from .ledger import INDEX, TABLE, load, progress_rows, sealed, verify_summary


@pytest.fixture(scope="module")
def packets():
    data = open_archive()
    rows = sealed(load(), data)
    return rows, data["results"]


def test_complete_registration_and_table(packets):
    rows, entries = packets
    groups = split(rows)
    assert len(groups) == 22 and len(entries) == 94
    assert sum(r["required"] for r in rows[:22]) == 21
    assert all(r["in_time"] and r["pass_95"] is None and r["N"] == 100+r["new_N"] for r in rows)
    assert TABLE.read_text("utf8") == render(rows)
    assert sum(r["branches"]["unrestricted"]["service"] for r in rows[:22]) == 7
    assert sum(r["branches"]["unrestricted"]["missed_groups"] == 0 for r in rows[:22]) == 5
    assert sum(r["branches"]["unrestricted"]["lost_again"] for r in rows[:22]) == 200
    assert sum(r["branches"]["unrestricted"]["newly_saved"] for r in rows[:22]) == 200
    assert len({(r["scenario_id"], r["run_id"]) for r in progress_rows()
                if r["pass_95"] is None and r["evidence_type"] == "synthetic"}) == 94


def test_edit_minimum_is_not_zero_served(packets):
    rows, _ = packets
    assert sum(r["branches"]["capped"]["status"] == "certified_empty" for r in rows) == 41
    assert sum(r["branches"]["capped_entrants"]["status"] == "certified_empty" for r in rows) == 30
    for r in rows:
        a = r["branches"]["unrestricted"]
        b = r["branches"]["capped"]
        assert a["absolute_K_exact"] and a["score_matched"]
        if r["cap"] < r["ceiling"]["required_edits"]:
            assert "K" not in b and b["status"] == "certified_empty"
        else:
            assert b["K"] == a["K"] and b["absolute_K_exact"] and b["score_matched"]
    closed = rows[21]["branches"]["capped"]
    assert closed["K"] == 0 and closed["student"]["active_p95"] is None


def test_late_offers_and_priority_injury(packets):
    rows, _ = packets
    groups = split(rows)
    for level, need in (("light", 2), ("medium", 5), ("heavy", 10)):
        d = groups["demand_surge." + level]
        c = groups["compound." + level]
        assert all(x["branches"]["unrestricted"]["recovery"] is None for x in d)
        assert minimum(d, "recovery", cap=True) == "n/a"
        assert minimum(d, "overall", cap=True) == ("2 × 5" if need == 10 else "0")
        assert minimum(d, "newcomers", cap=True) == f"2 × {need}"
        assert minimum(c, "newcomers", cap=True) == "empty"
        assert minimum(c, "newcomers", cap=False) == "unmet"
        for i, row in enumerate(d[3:], 1):
            offer = row["branches"]["unrestricted"]
            assert offer["new_K"] == min(i, need)
            assert (offer["added"], offer["additional_duty_minutes"], offer["extra_room_meetings"]) == (2, 240, 4)
            assert offer["instructor"]["adjacent_higher"] == 1
        for i, row in enumerate(c[3:], 1):
            alternate = row["branches"]["require_entrants"]
            standard = row["branches"]["unrestricted"]
            assert standard["K"] == standard["recovered"] == 40
            assert alternate["K"] == 20+min(i, need) and alternate["recovered"] == 20
            assert alternate["edited"] == standard["edited"] + 2


@pytest.mark.parametrize("key,value", [("K", 99), ("hard_violations", 1),
                                       ("within_edits", False), ("service", False)])
def test_fabricated_summary_rejected(packets, key, value):
    rows, entries = packets
    r = deepcopy(rows[0])
    r["branches"]["unrestricted"][key] = value
    with pytest.raises(Invalid):
        verify_summary(r, entries[0])


def test_contaminated_replay(tmp_path: Path, packets):
    rows, entries = packets
    obj = read(INDEX)
    obj["json_zlib_base64"] += "AAAA"
    dest = tmp_path / "aggregates.json"
    save(dest, obj)
    with pytest.raises(ValueError):
        load(dest)
    for edit in (dict(pass_95=True), dict(elapsed_ns=1), dict(in_time=False)):
        with pytest.raises(Invalid):
            verify_summary(dict(rows[0], **edit), entries[0])
