from .ledger import records,progress_rows


def test_grid_keeps_unresolved_cells_and_exact_boundary():
    results=list(records())
    assert len(results)==24
    assert sum(r["summary"]["K"] is None for r,c,s in results)==12
    assert all(r["summary"]["pass_95"] is None for r,c,s in results)
    indexed={r["label"]:r for r,c,s in results}
    for k,target in (("at",9500),("below",9499)):
        row=indexed[k+"-flow"]
        assert row["summary"]["K"]==target
        assert row["summary"]["threshold_met"]==(target==9500)
        assert row["summary"]["groups_below"]>0
    deep=indexed["deep-flow"]["raw"]
    assert deep["routes"] is None and int(deep["represented_paths"])==9**20
    assert deep["flow_arcs"]==1890
    assert len(list(progress_rows()))==32
