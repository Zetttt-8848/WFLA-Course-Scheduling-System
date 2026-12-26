"""Audit the room follow-up grid before any optimization."""
from collections import Counter

from .room_grid import panels,steps,progress_rows,SPEC,DESIGN


def test_room_budget_frozen():
    rows=list(panels())
    assert SPEC["limits"]==DESIGN["limits"] and SPEC["seed"]==DESIGN["seed"]
    assert len(rows)==len(set(r["scenario_id"] for r in rows))==63
    assert sum(not r["increment"] for r in rows)==30
    assert Counter(x for r in rows for x in r["policies"])==Counter({label:30 for label in SPEC["experiments"]})
    for r in rows:
        c=r["source"]
        n=c["cohort"]
        cap=40-DESIGN["background"][c["background"]]["ise382"]
        d=steps(c)["threshold_budget"]
        assert 100*(cap+d)>=95*n
        assert d==0 or 100*(cap+d-1)<95*n
        assert 40+r["increment"]<=47
    assert len(list(progress_rows()))==126
