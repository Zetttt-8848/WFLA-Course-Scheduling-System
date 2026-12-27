"""No proof row is an additional enrollment or timed incident result."""
from . import duty, duty_progress, duty_study, online_study
from .study import read


def test_only_conditional_certificates():
    rows = list(duty_progress.rows())
    prior = read(online_study.ARCHIVE)["results"]
    packet = read(duty_study.ARCHIVE)
    assert len(rows) == len({row["scenario_id"] for row in rows}) == 8
    for row, (key, case) in zip(rows, packet["results"].items(), strict=True):
        old = prior[key + "-indexed"]
        limits = case["result"]["proof"]["layers"][duty.LAYER[-1]]
        assert all(row[k] is None for k in ("K", "pass_95", "hard_violations", "recovered", "newly_unserved"))
        assert row["affected"] == old["result"]["affected"]
        c = row["coverage"]
        assert c["proof_only"] and c["indexed_receipt"] == old["receipt"]
        assert c["original_K"] == old["result"]["K"]
        assert c["recovered_by_deadline"] == old["result"]["recovered_by_deadline"]
        assert c["recovered_offline"] == old["result"]["recovered_offline"]
        assert c["recovered_offline"] <= c["affected_upper"] == limits["affected_upper"]
        assert c["overall_upper"] == limits["overall_upper"]
