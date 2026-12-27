"""Ensure each registered condition remains distinct and cannot claim institutional acceptance."""
from . import faculty_cut_progress as progress


def test_registered_progress():
    records = list(progress.rows())
    assert len(records) == len({(x["scenario_id"], x["run_id"]) for x in records}) == 8
    for row in records:
        assert row["evidence_type"] == "synthetic" and row["pass_95"] is None
        assert row["recovered"] is None and row["N"] > 0
        assert row["K"] is row["hard_violations"] is None
        source = row["coverage"]["original"]
        assert row["affected"] == source["affected"]
        for bound in row["coverage"]["conditions"].values():
            assert bound["limits"]["affected_upper"] >= source["recovered"]
            assert bound["matched"] + bound["minimum_closed"] == bound["considered"]
