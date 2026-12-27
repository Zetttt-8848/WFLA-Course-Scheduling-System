"""Ensure each registered condition remains distinct and cannot claim institutional acceptance."""
from . import duty_envelope_progress as progress


def test_registered_progress():
    records = list(progress.rows())
    assert len(records) == len({(x["scenario_id"], x["run_id"]) for x in records}) == 112
    for row in records:
        assert row["evidence_type"] == "synthetic" and row["pass_95"] is None
        assert row["recovered"] is None and row["N"] > 0
        data = row["coverage"]
        assert data["counterfactual"] and not data["authorized"]
        if row["status"] == "witness":
            assert row["K"] == row["N"] - row["affected"] + data["recovered_offline"]
            assert row["hard_violations"] == row["newly_unserved"] == 0
        else:
            assert row["K"] is row["hard_violations"] is data["recovered_offline"] is None
