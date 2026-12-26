"""Observed fixed-room grid. Counts are conditional, including the threshold counterexample."""
from collections import Counter
from copy import deepcopy

import pytest

from .run import ARCHIVE,read,validate
from .ledger import records,progress_rows,sheets,classify


def test_all_cells_limited_by_clock_or_seats():
    rows=list(records())
    assert len(rows)==len(list(progress_rows()))==90
    selected=[]
    for c,r in rows:
        q=classify(c,r)
        assert q["reached_bound"] and r["summary"]["pass_95"] is None
        assert not r["summary"]["hard_violations"] and r["scores"]["budget"]["minutes"]==39280
        assert r["raw"]["status"]=="OPTIMAL"
        if r["mode"]=="rest":
            assert not r["scores"]["comparison"]["edits"]
        if r["mode"]=="flow":
            selected.append((q["all_budget_and_count_met"],q["target_count_met"]))
            if c["scenario_id"]=="ise-38-minutes-10-shared":
                assert (c["N"],r["summary"]["K"],q["ise_n"],q["ise"])==(202,200,38,36)
                assert not q["target_count_met"] and r["summary"]["threshold_met"]
    assert Counter(selected)=={(True,True):10,(True,False):8,(False,False):12}
    for sheet in sheets().values():
        assert all(len(r)==len(sheet[0]) for r in sheet)


def test_omission_fails_even_with_recomputed_digest():
    from ..campus.protocol import digest
    report=deepcopy(read(ARCHIVE))
    report["payload"]["panels"].pop()
    report["hash"]=digest(report["payload"])
    with pytest.raises(ValueError):
        validate(report)
