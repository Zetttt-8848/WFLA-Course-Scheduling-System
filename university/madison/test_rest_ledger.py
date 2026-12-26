import json
import pytest
from .rest_ledger import archived_v2,progress_rows,DATA
from .weekday_cut import bound,SETS


def test_registered_time_comparisons_keep_their_rosters_and_costs():
    data=list(progress_rows())
    assert len(data)==66 and all(q["pass_95"] is None and q["hard_violations"]==0 for q in data)
    assert not any(q["coverage"]["prior_improved"] or q["coverage"]["simulated_threshold"] for q in data)
    rest=[q["coverage"] for q in data if q["coverage"]["condition"]["mode"]=="rest"]
    assert len(rest)==44 and all(not q["secondary_losses"] for q in rest)
    item,=[q for q in data if q["scenario_id"]=="fig-reference-same-building-limits-wf-rest-11"]
    assert item["K"]==880 and item["N"]==1320
    assert item["coverage"]["student"]["peak_improved"]==220
    assert item["coverage"]["student"]["long_gaps_worse"]==0
    assert item["coverage"]["student"]["active_after"]==720
    assert item["coverage"]["instructor"]["peak_improved"]==6


def test_cannot_change_the_denominator_and_update_k_only(tmp_path):
    first=json.loads(DATA.read_text("utf8").splitlines()[0])
    first["summary"].update(N=880,K=880)
    path=tmp_path/"corrupt.jsonl"
    path.write_text(json.dumps(first),"utf8")
    with pytest.raises(ValueError,match="roster"):
        next(archived_v2(path))


def test_sum_cut_uses_only_unavoidable_minutes_for_selected_days():
    # Three blocks each either TR or WF. The weekly subset {T,W} always gets one of each.
    fixed=[sum((225,0,225,0,0)[k] for k in s) for s in SETS]
    short=[sum((150,0,150,0,150)[k] for k in s) for s in SETS]
    flexible=[225*min(len(set(s)&v) for v in ({1,3},{2,4})) for s in SETS]
    rows={"x":fixed,"y":short,**{j:flexible for j in "abc"}}
    proof=bound(rows,rows)
    assert proof["floor"]==525 and proof["days"]==["T","W"]
    assert sum(proof["charges"].values())==1050
