"""Immutable public timing study. Feasible plans do not certify an enrollment."""
from copy import deepcopy

import pytest
from .audit import Rejected
from .calendar import HERE
from .paired import compare
from .paired_ledger import progress_rows, reviewed, table
from .run import inspect, save, seal


def test_second_pass_timed_all_events():
    b = reviewed(full=True)
    a = inspect()
    g = b["paired"]["building/campus"]
    assert (g["pairs"], g["v1_late"], g["v2_late"], g["v2_incomplete"]) == (41, 3, 0, 3)
    assert (g["v1_on_time_total"], g["v2_on_time_total"]) == (2893785, 4017905)
    assert all(r["total_worse"] == r["ug_worse"] == r["moves_worse"] ==
               r["waste_worse"] == 0 for r in b["paired"].values())
    assert g["initial"] == 42963 and g["retained"] == 8881
    rows = list(progress_rows())
    assert len(rows) == 1053 and all(
        r["K"] is None and r["N"] is None and r["pass_95"] is None and
        r["evidence_type"] == "public_simulation" and
        r["status"] in ("observed_only", "not_applicable") for r in rows)
    rendered = table(a, b)
    assert rendered == (HERE / "PAIRED.md").read_text("utf8")
    assert rendered.count("Late") == 3 and rendered.count("Open cost bound") == 3
    assert rendered.count("No dated occupancy") == 9


def test_prior_cannot_be_replaced_and_new_solution_cannot_be_relabelled(tmp_path):
    a = inspect()
    b = reviewed()
    first = deepcopy(a)
    first["trials"][0]["plans"][0]["peak_mib"] = 1
    with pytest.raises(Rejected):
        compare(first, b)
    for label, edit in [
        ("coverage", lambda p: p["trials"][2]["plans"][1]["objectives"].__setitem__(0, 5000)),
        ("code", lambda p: p["study"]["registration"].update(code="other")),
        ("clock", lambda p: p["trials"][0]["plans"][0].update(total_seconds=0)),
        ("condition", lambda p: p["trials"][0].update(closed=[])),
        ("scenario", lambda p: p["trials"][0].update(scenario="room/wrong")),
    ]:
        damaged = deepcopy(b)
        edit(damaged)
        dst = tmp_path / (label + ".json")
        save(dst, seal(damaged))
        with pytest.raises(Rejected):
            reviewed(dst)
