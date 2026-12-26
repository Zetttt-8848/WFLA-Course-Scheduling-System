from .econ_follow import progress_rows,discussions,PROTECTION,CANCEL


def test_every_followup_includes_every_base_case_and_every_discussion():
    rows=list(progress_rows())
    assert len(rows)==36
    assert len(discussions())==len(set(discussions()))==173
    assert len({(r["run_id"],r["scenario_id"]) for r in rows})==36
    assert all(r["evidence_type"]=="public_simulation" and r["status"]=="registered" and
               r.get("K") is r.get("pass_95") is None for r in rows)
    assert all(set(guards)>= {"peak","adjacent"} for guards in PROTECTION["guards"].values())
    assert sum(len(r["coverage"].get("guard_objectives",[])) for r in rows)==90
    assert sum(len(r["coverage"].get("closures",[])) for r in rows)==3114
    for entry in rows:
        cov=entry["coverage"]
        if "closures" in cov:
            assert cov["closures"]==discussions()
            assert set(cov["counts"])==set(cov["closures"])
            assert cov["methods"]==CANCEL["methods"]
