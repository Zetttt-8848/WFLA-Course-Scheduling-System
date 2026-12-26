import pytest
from . import berkeley_requirements as r


def test_coverage_and_sources():
    rows = {t["course"]:t for t in r.rules()}
    assert len(rows)==90
    assert all(t["references"] and t["seats"] is None for t in rows.values())
    assert rows["EECS 149"]["prior_all"][-1]==["ELENG 64"]
    assert rows["EECS 149"]["review"][-1].startswith("catalog_repeats_66")
    assert not rows["ECON 131"]["prior_all"] and rows["ECON 131"]["review"]
    assert r.summary()["timed_ccns"]==716


def test_formal_enforcement_vs_display():
    x = r.screen("ELENG 66",prior=["PHYSICS 89"],grades={"PHYSICS 89":"C-"})
    assert x["prior_code_gaps"]==[["MATH 54"]]
    assert x["term_prior_code_gaps"]==[]
    assert x["grade_signal"]=="at_least_one_meets_threshold"
    assert x["eligibility_verified"] is None
    assert r.screen("ELENG 64",prior=["MATH 54"])["grade_signal"]=="grade_unknown"
    assert r.screen("ELENG 64",prior=["MATH 54"],grades={"MATH 54":"D+"})["grade_signal"]=="below_threshold"
    assert r.screen("ELENG 64",same_term=["MATH 54"])["term_prior_code_gaps"]
    y = r.screen("EECS 183",prior=["COMPSCI C182"],grades={"COMPSCI C182":"A"})
    assert not y["prior_code_gaps"] and y["term_prior_code_gaps"]
    assert y["grade_signal"]=="listed_code_not_found"
    assert r.screen("EECS 183",prior=["COMPSCI 189"],grades={"COMPSCI 189":"B+"})["grade_signal"]=="below_threshold"
    with pytest.raises(ValueError):
        r.screen("ELENG 66",grades={"MATH 54":"A"})
    with pytest.raises(ValueError):
        r.screen("ELENG 66",prior="MATH 54")


def test_concurrent_and_nonbinding():
    x = r.screen("COMPSCI 180",prior=["COMPSCI 61B","MATH 53","MATH 54"])
    assert not x["prior_code_gaps"] and x["term_concurrent_gaps"]==[["COMPSCI C182","COMPSCI 189"]]
    z = r.screen("COMPSCI 186",same_term=["COMPSCI 47C"],transfer=True)
    assert z["rule"]["check_stage"]=="not_enforced_fall_2026"
    assert not z["residual_code_gaps"]
    assert r.screen("COMPSCI 186",same_term=["COMPSCI 47C"])["residual_code_gaps"]
    assert not r.screen("COMPSCI 61A",same_term=["MATH 1A"])["residual_code_gaps"]
    assert r.screen("COMPSCI 61A",same_term=["MATH 51"])["residual_code_gaps"]
    x = r.screen("EECS 151",same_term=["EECS 151LA"])
    assert x["companion"]["same_term_candidates"]==["EECS 151LA"]
    assert x["companion"]["verified"] is None
    y = r.screen("EECS 151LB",prior=["EECS 151"])
    assert y["companion"]["prior_candidates"]==["EECS 151"]
    assert not any("ELENG 105" in group for group in y["prior_code_gaps"])


def test_program_and_course_scopes():
    x = r.screen("ECON 141",prior=["ECON 1","MATH 53","MATH 54","STAT 135","ECON 140"])
    assert not x["prior_code_gaps"] and x["prior_credit_flags"]==["ECON 140"]
    econ = r.program_context()["economics"]
    assert "STAT C131A" in econ["statistics_any"]
    assert r.screen("ECON 140",prior=["ECON 2","STAT C131A"])["prior_code_gaps"]
    stat = r.screen("STAT 135",prior=["STAT 134","MATH 54"])
    assert not stat["prior_code_gaps"] and stat["rule"]["suggested_concurrent"]==["STAT 133"]
    assert r.screen("MATH 54",prior=["MATH 52","MATH 56"])["prior_credit_flags"]==["MATH 56"]
    with pytest.raises(KeyError):
        r.screen("COMPSCI 182")
