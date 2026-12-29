"""Ensure each registered condition remains distinct and cannot claim institutional acceptance."""
from . import physical_changes_progress as progress


def test_registered_progress():
    records = list(progress.rows())
    assert len(records) == len({(x["scenario_id"], x["run_id"]) for x in records}) == 60
    for row in records:
        assert row["evidence_type"] == "synthetic" and row["pass_95"] is None
        assert row["recovered"] is None and row["N"] > 0
        assert row["K"] is row["hard_violations"] is None
        pair = row["coverage"]
        left, right = (pair["controls"][pair[k]] for k in ("left", "right"))
        delta = pair["changes"]
        if delta is None:
            assert left["K"] is None or right["K"] is None
            assert row["status"] == "missing_witness"
        else:
            users = delta["students"]
            assert users["complete_gain"] - users["complete_loss"] == right["K"] - left["K"]
