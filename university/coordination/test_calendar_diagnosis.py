"""Capacity is checked without changing a single original option or assignment."""
from copy import deepcopy

import pytest

from ..campus import fixtures
from ..campus.protocol import cohort, digest, freeze
from ..campus.schema import Invalid
from . import calendar_diagnosis as diagnosis
from . import calendar_routing as task, new_offerings_audit as examples


def measure(doc):
    people = cohort(doc)[0]
    old = digest(doc)
    conditions = diagnosis.conditions(doc, people)
    bounds = task.study.possible(doc)
    blind, m, _ = task.blind_input(doc, freeze(doc))
    candidate = task.planner.execute(blind, manifest=m)
    checked = candidate["audit"]
    methods = {label: checked for label in task.ROLES}
    methods["published"] = None
    methods["blind"] = checked
    report = diagnosis.examine(people, bounds, conditions, methods)
    assert digest(doc) == old and report["pass_95"] is None
    assert not report["changes"]["published"]["comparable"]
    return report, diagnosis.highlights(report)


@pytest.mark.parametrize("name", ("lock", "blocked", "alternative", "directed", "reservation", "access0", "access1"))
def test_minima_never_disprove_a_valid_award(name):
    doc = examples.altered(name)
    best = examples.enumerate_all(doc)
    result, score = measure(doc)
    assert score["old_verified_K"] == best["K"]
    if best["K"] is not None:
        assert best["K"] <= score["limits"]["raw_upper"]
        assert score["limits"]["H"] >= best["K"]
        for row in result["outcomes"]["blind"]["groups"]:
            assert row["N"] - row["K"] == sum(row["limits"][k] for k in
                                                ("missing_path", "more_excluded", "unresolved_gap"))
    else:
        assert score["groups_below"] is None and score["statuses"]["unresolved"] == score["N"]


def test_overlapping_labels_do_not_multiply_people():
    d = fixtures.cross_listed()
    for student in d["students"]:
        student["majors"] = ["A", "B"]
    d["students"][0]["campus"] = "Annex"
    result, summary = measure(d)
    assert summary["N"] == 34 and summary["old_verified_K"] == 30
    assert summary["limits"]["raw_upper"] == 30 and summary["limits"]["raw_tight"]
    assert result["outcomes"]["blind"]["axes"]["major"]["membership_count"] == 68
    assert result["outcomes"]["blind"]["axes"]["campus"]["membership_count"] == 34
    assert sum(summary["statuses"].values()) == 34


def test_forced_overlap_and_wrong_cohort():
    d = examples.altered("directed")
    # The two required courses now meet at the same time.
    for section in d["sections"]:
        for option in section["options"]:
            option["pattern"] = "M1"
    people = cohort(d)[0]
    conditions = diagnosis.conditions(d, people)
    data = conditions["relaxed"][conditions["identities"][0]["members"]]
    assert data["K_upper"] == 0 and data["no_bundle"]
    assert any("overlap" in kind for x in data["no_bundle"] for kind in x["first_conflict"])
    smaller = deepcopy(people)
    smaller.pop(next(iter(smaller)))
    with pytest.raises(Invalid):
        diagnosis.conditions(d, smaller)
    with pytest.raises(Invalid):
        diagnosis.conditions(dict(d, evidence_type="real_full"), people)
