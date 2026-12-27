"""Recompute all population margins, headline bounds and load gaps offline."""
from copy import deepcopy

import pytest

from .second import DOCUMENT, confirm, limits, load, progress_rows, report


@pytest.fixture(scope="module")
def packet():
    return load()


def test_two_graphs_complete(packet):
    assert len(packet["results"]) == 28
    assert limits(packet,"joint") == (24,31)
    assert limits(packet,"bracket") == (15,21)
    assert report(packet) == DOCUMENT.read_text("utf8")
    rows = list(progress_rows())
    assert len(rows) == len({(r["scenario_id"],r["run_id"]) for r in rows}) == 28
    assert all(all(r[k] is None for k in ("N","K","pass_95","hard_violations"))
               and r["evidence_type"] == "public_simulation" for r in rows)


def test_more_slots_can_still_report_unresolved(packet):
    rows = [r for r in packet["results"] if r["case"]["scope"]=="joint"]
    results = {r["case"]["slots"]:r["result"] for r in rows}
    assert results[26]["result"]["edges"] == 9
    assert results[27]["result"]["edges"] == 10
    assert results[30]["result"]["edges"] == 1
    assert results[40]["result"]["edges"] == 0
    assert all(results[n]["status"] == "unresolved" for n in range(24,31))
    assert all(results[n]["status"] == "clear" for n in (31,32,33,36,40,48))


@pytest.mark.parametrize("defect",["disappeared","switched","invented","floor","time"])
def test_independent_margins_even_with_new_receipt(packet,defect):
    from .audit import fingerprint
    bad = deepcopy(packet)
    row = next(r for r in bad["results"] if r["case"]==dict(scope="joint",slots=30))
    entry = row["result"]
    final = entry["result"]
    if defect=="disappeared":
        final["by_load"]["8+"]["people"] -= 1
    elif defect=="switched":
        for level,step in zip(("0","1"),(1,-1),strict=True):
            for metric in ("people","clean"):
                final["by_level_load"][level+"/4-5"][metric] += step
    elif defect=="invented":
        entry["initial"]["affected"] += 1
    elif defect=="floor":
        entry["arithmetic"]["dispersion"] -= 1
    else:
        row["elapsed_ns"] = 121_000_000_000
    row["receipt"] = fingerprint(entry)
    with pytest.raises(ValueError):
        confirm(bad)
