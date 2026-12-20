import pytest

from . import brown_progression as prog


def test_graduating_cohort_course_and_cs():
    d = prog.read(prog.FILE)
    coverage, = prog.validate(d)
    assert coverage["unique_subjects"] == 19 and coverage["stage_profiles"] == 21
    assert list(prog.progress_rows())[0]["status"] == "reference_only"
    facts = d["facts"]
    assert facts["course"]["counts"]["ECON0110"] == 2911
    assert facts["cs"]["counts"]["MATH0520"] == 645 and facts["cs"]["cs_completers"] == 808
    assert "cs/CSCI1300" not in facts and facts["cs"]["counts"]["CSCI1300"] == 283
    assert facts["cs/MATH0520"][0] == "50.833333333"
    assert facts["course/MATH0520"][0] == "51.539802440"
    assert not prog.compatible(645, facts["cs/MATH0520"])
    assert prog.compatible(20, ["35", "40", "20", "5"])


def test_wrong_percentage_or_overlap_is_detected():
    f = prog.read(prog.FILE)["facts"]
    f["cs"]["counts"]["MATH0520"] = 2209
    with pytest.raises(ValueError):
        prog.reconcile(f)
    f["cs"]["counts"]["MATH0520"] = 645
    f["course/APMA1650"][1] = "30.000000000"
    with pytest.raises(ValueError, match="sum"):
        prog.reconcile(f)
