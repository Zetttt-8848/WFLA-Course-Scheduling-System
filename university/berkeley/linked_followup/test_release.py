"""Check the reviewed release without a second attempt at any registered panel."""
from collections import Counter
from copy import deepcopy

import pytest

from ...campus.protocol import digest
from ...campus.runner import read
from ..retime_run import PARENT, baselines
from . import archive, report, screen, supplement
from .source import CONTROL

FROZEN = "dea4d6b3ed439ea0e130698ab7f041c4ad9034aaeb5c85bb11e80049d520a539"
COMMIT = "3332346502d7fe9a96658cfa769b4c200b6db1db"


@pytest.fixture(scope="module")
def release():
    result = read(archive.RELEASE)
    assert result["hash"] == FROZEN
    assert result["payload"]["registration"]["environment"]["commit"] == COMMIT
    return result


def test_no_gate_can_count_the_cross_level_clash(release):
    rows = list(report.quick(release))
    assert len(rows) == 18 * (1 + 6 * 2)
    assert Counter((r["attempt"]["log"]["status"], bool(r["identity"]["fixed_conflicts"]))
                   for r in rows) == {
        ("OPTIMAL", False): 96, ("OPTIMAL", True): 48, ("CONTROL", False): 12,
        ("CONTROL", True): 6, ("SCREENED", False): 48, ("SCREENED", True): 24}
    assert all(r["within_budget"] for r in rows)
    assert all(all(d["closed"] and d["bound"] == d["reference"] for d in r["review"]["proof"].values())
               for r in rows if r["attempt"]["log"]["status"] == "OPTIMAL")
    flat = list(report.progress_rows())
    assert len(flat) == 234
    assert all(x["pass_95"] is None and x["evidence_type"] == "public_simulation" for x in flat)
    assert sum(x["K"] is not None for x in flat) == 108
    assert sum(x["hard_violations"] == 13 for x in flat) == 54
    assert all(x["K"] is None and x["coverage"]["simulated_line"] is None
               for x in flat if "walk15" in x["scenario_id"])
    assert all(x["K"] is None or x["hard_violations"] == 0 for x in flat)


def test_clock_choices_complete_and_filter_digests(release):
    panel = release["payload"]["registration"]["screen"]
    assert sum(r["total"] for r in panel.values()) == 20412
    assert sum(r["retained"] for r in panel.values()) == 4536
    for k, row in panel.items():
        assert row["total"] == 3402
        assert row["retained"] == (0 if k.endswith("MW1700") else 1134)
        assert row["ordered_digest"] == digest(list(screen.product_rows(k)))


def test_long_gap_comparison_and_the_fixed_transfer_barrier(release):
    keys = {(r["identity"]["case"], r["identity"]["pair"], r["identity"]["policy"]): r["review"]["score"]
            for r in report.quick(release)}
    group = "econ-100-walk10-lower_reported"
    old = keys[group, CONTROL, "fixed"]
    mon = keys[group, "M1500__MW1830", "edge_guard"]
    eve = keys[group, "posted__MW2000", "edge_guard"]
    assert old["checked_K"] == 4780 and mon["checked_K"] == eve["checked_K"] == 4822
    assert old["pair_K"] == 0 and mon["pair_K"] == eve["pair_K"] == 42
    assert mon["changed_people"] == 69 and eve["changed_people"] == 447
    assert mon["student_worse"]["long_gaps"] == 0 and eve["student_worse"]["long_gaps"] == 354
    strict = keys["econ-100-walk15-lower_reported", "M1500__MW2000", "edge_guard"]
    assert strict["conflicts"] == 13 and strict["checked_K"] is None
    assert strict["conditional_K"] == 4607 and strict["groups_below"] == 8
    assert strict["worst"]["K"] == 19 and strict["worst"]["N"] == 47


def test_forged_join_rejected_even_after_rehash(release):
    amended = deepcopy(release)
    row = next(r for r in amended["payload"]["rows"]
               if r["review"]["score"] and r["identity"]["fixed_conflicts"])
    row["review"]["score"]["checked_K"] = row["review"]["score"]["conditional_K"]
    amended["hash"] = digest(amended["payload"])
    with pytest.raises(ValueError, match="Changed service gate"):
        list(report.quick(amended))


def test_replay_actual_edited_plan_and_tampered_prices(release):
    case, original = next(baselines(read(PARENT), False))
    pair, mode = "M1500__MW1830", "edge_guard"
    args = (case, original, pair, mode)
    identity = archive.task(*args, digest(release["payload"]["registration"]))
    row, = [r for r in release["payload"]["rows"] if r["identity"] == identity]
    facts = archive.verify_row(row, args, identity, expanded=True)
    assert facts["retimed_discussions"] == 1 and facts["conditional_metrics"]["continuous"]["worse"] == 0
    corrupt = deepcopy(row)
    corrupt["review"]["proof"]["gain"]["prices"]["fake"] = 1
    with pytest.raises(ValueError, match="Invalid resource price"):
        archive.verify_row(corrupt, args, identity)
    corrupt = deepcopy(row)
    corrupt["attempt"]["candidate"]["discussions"]["21874"] = 720
    corrupt["attempt_hash"] = digest(corrupt["attempt"])
    with pytest.raises(ValueError, match="unavailable discussion"):
        archive.verify_row(corrupt, args, identity)


def test_new_pages_do_not_invent_a_room_or_relax_travel():
    reference = supplement.expected()
    summary = supplement.verify(reference)
    assert summary["transition_min"] == 10 and summary["deficit_at_15"] == 5
    assert summary["shared_days"] == 13 and summary["unknown_room"] == 1
    assert summary["confirmed_identity"] is summary["authorization"] is None
    reference["19262"]["meetings"][0]["room"] = "Evans 648"
    with pytest.raises(ValueError):
        supplement.verify(reference)
