"""Protect the public panel, all three ledger comparisons and the independent review path."""
from copy import deepcopy
from collections import Counter

import pytest

from ..campus.protocol import digest
from ..campus.schema import Invalid
from . import calendar_comfort_study as study
from . import calendar_comfort_progress as ledger
from . import calendar_comfort_report as report
from . import calendar_comfort_review as review
from . import calendar_comfort_audit as audit
from .calendar_comfort import WEIGHTS, BUCKETS


@pytest.fixture(scope="module")
def data():
    return study.read(study.ARCHIVE), study.baseline()


def test_published_identity_budget_and_counts(data):
    packet, source = data
    assert digest(packet) == ledger.OBSERVED
    assert study.validate(packet, source)
    assert report.table(packet) == study.TABLE.read_text("utf8")
    assert Counter(r["attempt"]["identity"]["split"] for r in packet["results"]) == {
        "development": 29, "transfer": 12}
    for row, prior in zip(packet["results"], source["results"], strict=True):
        summary = row["result"]
        assert summary["source"] == review.observed(prior)
        assert summary["source"]["K"] == prior["result"]["K"]
        assert summary["pass_95"] is row["pass_95"] is None
        if summary["checked"] is not None:
            assert set(summary["coverage"]) == set(BUCKETS)
            assert sum(summary["coverage"].values()) == summary["checked"] <= summary["domain"]
        if not summary["candidates"]:
            assert not summary["exhaustive"]
            continue
        details = study.details(row)
        assert set(summary["candidates"]) == set(WEIGHTS)
        assert set(details["schedules"]) == {v["plan"] for v in summary["candidates"].values()}
        for score in summary["candidates"].values():
            assert score["K"] == summary["source"]["K"] and score["N"] == summary["source"]["N"]
            assert score["hard_violations"] == 0 and score["pass_95"] is None
            assert score["roles"]["student"]["active"] == score["K"]
            assert score["roles"]["student"]["total"] == score["N"]
            for role in score["roles"].values():
                assert role["before"] >= role["after"] and role["worse"] == 0


def test_three_rows_per_calendar_keep_all_incomplete_students(data):
    packet, reference = data
    rows = list(ledger.progress_rows())
    assert len(rows) == 123 == len({(r["school_id"], r["run_id"]) for r in rows})
    assert all(r["pass_95"] is None and r["evidence_type"] == "synthetic" for r in rows)
    assert Counter(r["school_id"] for r in rows) == Counter({s["school"]: 3 for s in reference["results"]})
    low = [r for r in rows if r["school_id"] == "illinois.edu"]
    assert len(low) == 3 and all(r["N"] == 128 and r["coverage"]["source_K"] == 72 for r in low)
    assert all(r["coverage"]["source_threshold"] is False and r["K"] in (None, 72) for r in low)


def test_independent_full_walk_on_the_partial_case(data):
    packet, source = data
    i = source["registration"]["subjects"].index("illinois.edu")
    row, old = packet["results"][i], source["results"][i]
    details = study.details(row)
    if not row["result"]["candidates"]:
        assert row["result"]["exhaustive"] is False
        return
    original = review.reference(old, source["registration"]["checksums"])
    search = details["search"]
    assert audit.independent_walk(*original[1:], search, explain=True) == row["explanations"]
    assert digest(review.adjudicate(original, search)) == digest(details)
    spoiled = deepcopy(search)
    spoiled["proof"]["decisions"] = "0" * 64
    with pytest.raises(Invalid):
        audit.independent_walk(*original[1:], spoiled)


def test_post_hoc_replay_keeps_all_three_personal_vetoes(data):
    from . import calendar_comfort_vetoes as veto
    panel, reference = data
    found = []
    for row, previous in zip(panel["results"], reference["results"], strict=True):
        if not row["explanations"]["personal"]:
            continue
        original = review.reference(previous, reference["registration"]["checksums"])
        item, = veto.recheck(*original, row["result"])
        assert item["pass_95"] is None and item["category"] == "personal_loss"
        trip = item["roles"]["student"]["changes"]["travel_minutes"]
        assert trip["higher"] == trip["lower"] == 32 and trip["difference"]["total"] == 0
        found.append((row["school"], item["roles"]["student"]["losses"]))
    assert found == [("duke.edu", 32), ("emory.edu", 32), ("tufts.edu", 64)]


@pytest.mark.parametrize("what", ["source", "accept", "split", "seed", "timing", "receipt", "omit"])
def test_do_not_admit_edited_results(data, what):
    packet, source = data
    index = next(i for i, row in enumerate(packet["results"]) if row["result"]["candidates"])
    row = deepcopy(packet["results"][index])
    if what == "source":
        row["result"]["source"]["N"] -= 1
    elif what == "accept":
        row["result"]["pass_95"] = True
    elif what == "split":
        row["attempt"]["identity"]["split"] = "neither"
    elif what == "seed":
        row["attempt"]["identity"]["seed"] += 1
    elif what == "timing":
        row["timing"]["proposal_s"] += 0.1
    elif what == "receipt":
        row["proof"]["hash"] = "0" * 64
    else:
        del row["result"]["candidates"]["instructor"]
    with pytest.raises(Invalid):
        study.validate_row(row, source["results"][index], packet["registration"])
