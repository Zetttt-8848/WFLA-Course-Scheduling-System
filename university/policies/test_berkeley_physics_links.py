from collections import Counter
from itertools import permutations

import pytest

from . import berkeley_physics_links as data


def test_counts_checked_independently_on_every_three_by_three_relation():
    for mask in range(512):
        choices = {i:[j for j in range(3) if mask & (1<<(3*i+j))] for i in range(3)}
        mappings = [v for v in permutations(range(3)) if all(v[i] in choices[i] for i in range(3))]
        support = Counter((i,j) for p in mappings for i,j in enumerate(p))
        assert data._supports(choices) == (len(mappings),dict(support))


def test_forced_edges_and_reverse_panel_limits():
    check = {r["lab_ccn"]:r for r in data.reverse_checks()}
    assert {k:len(r["discussion_ccns"]) for k,r in check.items()} == {"22909":4,"22865":11}
    assert all(r["unique_discussion_from_panel"] is None for r in check.values())
    assert [r["keys"] for r in data.physics_options()] == [data.EXAMPLE]
    assert {r["keys"] for r in data.physics_options("conditional")} == {
        ("22957","22907","22906"),("22957","22909","22908"),("22958","23175","23174"),
        ("22958","23670","23671"),("22958","23672","23673")}
    options = list(data.physics_options("same_digits"))
    assert len(options) == 15 and len({r["lab_ccn"] for r in options}) == 15
    assert all(r["section_limits"][1:] == (47,47) and r["lab_room"] is None for r in options)
    assert sum(r["actual_pairing_confirmed"] is True for r in options) == 1
    assert all(r["actual_enrollment_authorization"] is None for r in options)
    with pytest.raises(ValueError):
        list(data.physics_options("certain"))


def test_complete_matchings_and_edge_conservation():
    rows = list(data.matchings())
    totals = {r["lecture_ccn"]:r["complete_matchings"] for r in rows}
    assert totals == {"22957":2,"22958":159}
    for kind in ("lab_ccn","discussion_ccn"):
        keys = {(r["lecture_ccn"],r[kind]) for r in rows}
        assert len(keys)==15
        for lec,k in keys:
            assert sum(x["supporting_matchings"] for x in rows if x[kind]==k) == totals[lec]
    assert {r["lecture_ccn"]:r["complete_matchings"] for r in data.matchings(use_margins=False)} == {
        "22957":6,"22958":19104774}
    assert data.enrollment_rules()["general_and_term_instructions_differ"]


def test_finals_and_optional_exams_do_not_double_count_the_prior_layer():
    finals = {r["ccn"]:r for r in data.finals()}
    assert len(finals)==7 and all(r["exam_seating_capacity"] is None for r in finals.values())
    assert finals["22957"]["start"] == "11:30" and finals["22957"]["end"]=="14:30"
    assert finals["22958"]["room_nominal"]["North Gate 105"]==146
    cs = finals["29179"]
    assert cs["corroboration"] and cs["date"]=="2026-12-17" and len(cs["rooms"])==8
    assert cs["room_nominal"]["Wheeler 204"] is None
    exam = list(data.fixed_exams(include_tentative=True))
    assert len(list(data.fixed_exams())) == 13 and len(exam) == 17
    assert len({(r["ccn"],r["role"],r["date"]) for r in exam}) == len(exam)
    assert sum(r["tentative"] for r in exam) == 4
    assert [r["room_labels"] for r in exam if r["tentative"] and r["ccn"]=="22957"] == [
        ["LAT102","LAT120","MOFF101","MOFF102"],["GPBB100","LAT120"]]
    assert next(data.progress_rows())["coverage"]["explicit_examples"] == 1
