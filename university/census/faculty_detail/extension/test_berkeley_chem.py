from collections import Counter
import pytest

from . import berkeley_chem as m


def test_no_double_counting_shared_components():
    rows = list(m.class_rows())
    assert len(rows) == len({r["class_number"] for r in rows}) == 53
    assert sum(r["enrolled"] for r in rows if r["kind"] == "LAB") == 656
    assert sum(r["enrolled"] for r in rows if r["kind"] == "DIS") == 802
    assert all(len(r["candidate_lectures"]) == 2 and r["meetings"][0]["first"]
               for r in rows if r["kind"] != "LEC")
    assert next(m.progress_rows())["coverage"]["verified_cross_course_students"] is None


@pytest.mark.parametrize("common", [0, 1, 250, 655, 656])
def test_every_generated_group_preserves_all_published_margins(common):
    plan = m.anonymous_model(common)
    assert plan["evidence_type"] == "public_simulation" and plan["true_common_students"] is None
    rows = {r["class_number"]: r for r in m.class_rows()}
    enrolled = Counter()
    assert plan["counts"] == {"paired": common, "1A_only": 802-common,
                              "1AL_only_requires_previous_pass": 656-common}
    for group in plan["groups"]:
        assert group["units"] in (2, 3, 5)
        assert group["prior_pass_assumed"] is (group["units"] == 2)
        for key in group["classes"]:
            enrolled[key] += group["count"]
    assert enrolled == {k: v["enrolled"] for k, v in rows.items()}


def test_impossible_request_and_mutations_fail_closed():
    for x in (-1, True, 657):
        with pytest.raises(ValueError):
            m.anonymous_model(x)
    d = m.read(m.FILE)
    c = d["controls"]
    with pytest.raises(ValueError, match="Cut"):
        m.check_cut(d["facts"], c["cut_source_side"], 655)
    c["maximum_assignment"][0]["count"] += 1
    with pytest.raises(ValueError, match="margins"):
        m.validate(d)


def test_missing_clock_and_conflicting_choices():
    d = m.read(m.FILE)
    f = d["facts"]
    dis = next(r for r in f[m.A + "-001 panel"] if r["section"] == "501")
    lab = f[m.L + "-001 panel"][0]
    impossible = {"classes": ["20903", dis["class_number"], "20911", lab["class_number"]], "count": 1}
    with pytest.raises(ValueError, match="Overlapping"):
        m.verify_assignments(f, [impossible])
    f[lab["class_number"]]["meetings"][0]["first"] = None
    with pytest.raises(ValueError):
        m.index(f)

def test_residual_reassignment_is_required_for_maximum():
    # The first augmenting path takes lab X for lecture A. Lecture B needs X, so A must be rerouted.
    cap = {("source", "A"): 1, ("source", "B"): 1, ("A", "X"): 3, ("A", "Y"): 3, ("B", "X"): 3,
           ("X", "X+"): 1, ("Y", "Y+"): 1, ("X+", "D"): 3, ("Y+", "D"): 3, ("D", "D+"): 2,
           ("D+", "L"): 3, ("L", "sink"): 2}
    groups, side = m.maximum(cap)
    assert {tuple(r["classes"]) for r in groups} == {("A", "D", "L", "Y"), ("B", "D", "L", "X")}
    assert side == ["source"] and sum(r["count"] for r in groups) == 2
