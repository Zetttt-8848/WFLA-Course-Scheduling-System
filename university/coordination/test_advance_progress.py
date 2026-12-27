"""Ensure each registered condition remains distinct and cannot claim institutional acceptance."""
from . import advance_progress as progress


def test_registered_progress():
    records = list(progress.rows())
    assert len(records) == len({(x["scenario_id"], x["run_id"]) for x in records}) == 8
    for row in records:
        assert row["evidence_type"] == "synthetic" and row["pass_95"] is None
        assert row["recovered"] is None and row["N"] > 0
        assert row["K"] is row["hard_violations"] is None
        assert row["affected"] is None
        data = row["coverage"]
        if "original" in data:
            assert data["potential_exposure"] >= data["original"]["affected"]
            for mode, bound in data["all_initial_plans"].items():
                assert bound["L"] == data["original_ceiling"][mode]["L"]
                assert bound["U"] == data["potential_exposure"]
