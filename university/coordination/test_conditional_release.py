"""Keep archival claims and progress rows tied to the complete registered synthetic panel."""
from copy import deepcopy

import pytest

from . import conditional_groups_study as study, conditional_groups_progress as progress
from .conditional_report import table
from .study import read


@pytest.fixture(scope="module")
def release():
    inp = study.sources()
    packet = read(study.ARCHIVE)
    assert study.validate(packet, inp)
    assert table(packet) == study.TABLE.read_text("utf8")
    return packet, inp


def test_all_controls_and_each_unmerged_group(release):
    packet, _ = release
    scores = [r["result"] for r in packet["results"]]
    assert len(scores) == 41 and sum(s["split"] == "transfer" for s in scores) == 12
    assert sum(s["N"] for s in scores) == 3584
    assert sum(s["nominal"] for s in scores) == 943
    assert all(s["A_exact"] == s["B_exact"] == s["others_exact"] == s["nominal"]
               and s["others_can_gain"] == 0 and s["protected_fixed_exact"] == s["fixed_objectives"] == 20
               and s["unavailable_controls"] == 0 for s in scores)
    misses = [r for r in packet["results"] if r["result"]["old_verified_K"] < r["result"]["target"]]
    assert [r["school"] for r in misses] == ["illinois.edu"]
    s = misses[0]["result"]
    assert (s["old_verified_K"], s["target"], s["N"], s["below"]) == (72, 122, 128, 11)
    assert (s["A_can_gain"], s["A_new_targets"], s["A_below_upper"]) == (7, 6, 5)
    payload = study.details(misses[0])
    scan, report = payload["scan"], payload["report"]
    grid = scan["support"]
    assert (grid["product"], grid["compatible"], grid["distinct"], grid["maximal"]) == (354294, 88064, 437, 69)
    assert [(v["minimum"], v["possible_grids"]) for v in grid["floors"]] == [(64, 2856), (72, 156)]
    group, = [g for g in scan["groups"] if g["labels"] == ["Speech & Hearing Science"]]
    k = group["index"]
    assert (group["K"], report["A"][k]["upper"], report["B"][k], report["others"][k]["upper"]) == (2, 34, 2, 2)
    a = report["candidates"][report["A"][k]["witness"]]["effects"]
    assert a["people"]["full_lost"] == a["people"]["full_gained"] == 32
    assert a["groups_lower"] == 11 and a["criteria"]["mandatory_units"]["down"] == 56
    assert a["workload"]["student"]["term"]["adjacent_high"]["higher"] == 64


def test_partial_results_cannot_mask_lost_courses_or_unknown_workloads(release):
    packet, _ = release
    record, = [r for r in packet["results"] if r["school"] == "illinois.edu"]
    report = study.details(record)["report"]
    p = report["candidates"]["P-request_units"]["effects"]
    q = report["candidates"]["Q-credits"]["effects"]
    assert p["totals"]["request_units"] == q["totals"]["request_units"] == 328
    assert p["people"]["added_items"] == 12 and not p["people"]["removed_items"]
    assert q["people"]["lost_mandatory"] == q["people"]["gained_mandatory"] == 24
    assert p["workload"]["student"]["term"]["peak"]["higher"] == 12
    assert q["workload"]["student"]["term"]["peak"]["higher"] == 36
    assert q["workload"]["student"]["term"]["gap_minutes"]["higher"] == 24
    assert q["workload"]["student"]["term"]["homework_minutes"]["after_missing"] == 128
    assert not p["workload"]["instructor"]["guard_violators"]
    assert not q["workload"]["instructor"]["guard_violators"]
    for mode in ("P+", "Q+"):
        assert all(v["lower"] == v["upper"] == report["controls"]["blind"]["totals"][criterion]
                   for criterion, v in report["fixed"][mode].items())


def test_progress_keeps_proofs_distinct_from_counterfactuals(release):
    entries = list(progress.progress_rows())
    assert len(entries) == len({(x["school_id"], x["run_id"]) for x in entries}) == 48
    assert all(x["pass_95"] is None and x["evidence_type"] == "synthetic" for x in entries)
    proofs = [x for x in entries if x["coverage"]["proof_only"]]
    trials = [x for x in entries if not x["coverage"]["proof_only"]]
    assert len(proofs) == 41 and all(x["K"] is None and x["hard_violations"] is None for x in proofs)
    assert len(trials) == 7 and all(x["K"] == 72 and x["N"] == 128 and x["hard_violations"] == 0
                                    and x["status"] == "verified_hypothetical" for x in trials)


def test_missing_campus_official_claim_or_corrupt_packet_is_rejected(release):
    packet, inputs = release
    with pytest.raises(ValueError):
        study.validate(dict(packet, results=packet["results"][1:]), inputs)
    changed = deepcopy(packet)
    changed["results"][0]["pass_95"] = True
    with pytest.raises(ValueError):
        study.validate(changed, inputs)
    changed["results"][0]["pass_95"] = None
    changed["results"][0]["proof"]["hash"] = "0"*64
    with pytest.raises(ValueError):
        study.validate(changed, inputs)
