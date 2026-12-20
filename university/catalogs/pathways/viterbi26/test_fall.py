from copy import deepcopy

import pytest

from . import fall
from .fall_check import replay


@pytest.fixture(scope="module")
def payload():
    return fall.run()


def test_no_implicit_course_rewrites():
    data = {"A 100A": {"component_pools": {"Lecture": {}}},
            "TEST 101": {"component_pools": {"Lecture": {}, "Lab": {}}}}
    assert fall.match("A 100a", data) == ("A 100A", "case")
    assert fall.match("A 100aL", data) == (None, "no_lab_evidence")
    assert fall.match("TEST 101L", data) == ("TEST 101", "lab_candidate")
    for name in ("TEST 101x", "A 100b", "A 100ag", "TEST 101aL", "TEST 101XL", "TEST 101g"):
        assert not fall.match(name, data)[0]
    assert fall.credit_comparison("2-4", {"units_min": 3, "units_max": 3}) == "range_overlap"
    assert fall.credit_comparison("4", {"units_min": 2, "units_max": 2}) == "disjoint"


def test_complete_crosswalk_and_independent_model(payload):
    cells, options, terms = payload
    assert (len(cells), len(options), len(terms)) == (1094, 902, 218)
    assert fall.summarize(payload) == fall.read_json(fall.MANIFEST)
    assert sum(r["screen_0"] == "weekly_witness" for r in terms) == 108
    assert sum(r["screen_15"] == "weekly_witness" for r in terms) == 59
    assert sum(bool(r["conflict_0"]) for r in terms) == 12
    assert sum(bool(r["conflict_15"]) for r in terms) == 64
    assert all(r["verified_registration"] is None and r["available_seats"] is None for r in options)
    assert all(r["K"] is r["N"] is None for r in terms)
    assert all(r["status"] == "unresolved_time" for r in options if r["course"] == "ENGR 102")
    assert len(list(fall.progress_rows())) == 6
    assert replay(terms) == {"no_closed_label_rows": 10, "no_weekly_combination": 50,
                             "unresolved_rows": 209, "weekly_witness": 167}


def test_three_way_alignment_and_incomplete_blocks(payload):
    _, _, terms = payload
    index = {(t["path"], t["year"]): t for t in terms}
    assert index["USC-sheet26-p58-1", 3]["conflict_0"] == [1, 3, 4]
    assert index["USC-sheet26-p34-1", 4]["conflict_0"] == [1, 2, 3, 4]
    assert index["USC-sheet26-p59-1", 2]["conflict_0"] == [1, 4]
    assert index["USC-sheet26-p59-1", 2]["screen_0"] == "unresolved_rows"
    assert index["USC-sheet26-p44-1", 1]["missing_options"] == [5]


def test_altered_export_cannot_claim_time_witness(payload):
    terms = deepcopy(payload[-1])
    sample = next(r["weekly_example_0"] for r in terms if r["weekly_example_0"])
    sample[next(iter(sample))][1].clear()
    with pytest.raises(ValueError, match="bundle"):
        replay(terms, exhaustive=False)
    with pytest.raises(ValueError, match="incomplete term"):
        replay(terms[1:], exhaustive=False)


def test_one_shared_id_cannot_fill_two_rows():
    a = fall.Candidate("A", ("x", "y"), 1)
    b = fall.Candidate("B", ("z", "y"), 2)
    c = fall.Candidate("A", ("w",), 4)
    assert fall.witness({1:[a], 2:[b]}) is None
    assert fall.witness({1:[a], 2:[c]}) is None
    assert fall.witness({1:[b], 2:[c]}) is not None
