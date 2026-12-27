"""Ensure each registered condition remains distinct and cannot claim institutional acceptance."""
from . import duty_expansion_progress as progress


def test_registered_progress():
    records = list(progress.rows())
    assert len(records) == len({(x["scenario_id"], x["run_id"]) for x in records}) == 28
    for row in records:
        assert row["evidence_type"] == "synthetic" and row["pass_95"] is None
        assert row["recovered"] is None and row["N"] > 0
        data = row["coverage"]
        case = data["condition"]
        assert data["counterfactual"] and not data["authorized"]
        assert row["K"] == case["K"]
        if case["best"] is not None:
            assert row["hard_violations"] == 0 and row["K"] == 500 + case["recovered"]
        else:
            assert row["K"] is row["hard_violations"] is None
