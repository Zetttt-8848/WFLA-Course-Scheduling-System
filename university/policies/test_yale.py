import pytest

from .yale import clocks, grouped, meetings, metadata, progress_rows, review, rules, summarize


def test_catalog_funnel():
    info = summarize()
    assert (info["subject_links"], info["pages_no_blocks"], info["source_blocks"]) == (122, 16, 2555)
    assert info["excluded"] == {"spring": 888, "compound": 77, "no_valid_code": 34}
    assert sum(info["excluded"].values()) + info["included_listings"] == info["source_blocks"]
    assert info["included_listings"] == 1556
    assert info["groups"] == 1087 == info["fall_only"] + info["both_terms"]
    assert info["multi_subject_groups"] == 362
    assert info["fall_timed_groups"] == 704 and len(list(meetings())) == 714
    assert next(progress_rows())["coverage"] == info
    assert metadata()["retrieved"] == rules()["retrieved"] == "2026-12-20"


def test_cross_listed_clocks_and_two_terms():
    catalog = grouped()
    assert sum(r["suffix"] == "a or b" for r in catalog) == 182
    assert sum(r["suffix"] == "a or b" and r["raw_clock"] != "HTBA" for r in catalog) == 6
    assert not any(r["intervals"] for r in catalog if r["suffix"] == "a or b")
    cs = [r for r in meetings() if "CPSC 4550" in r["codes"]]
    assert len(cs) == 1 and len(cs[0]["listings"]) == 2
    assert cs[0]["codes"] == ["CPSC 4550", "ECON 4425"]
    assert (cs[0]["days"], cs[0]["start"], cs[0]["end"]) == ("MW", "14:35", "15:50")
    assert all(r["section"] is None and r["room"] is None and r["seat_available"] is None
               for r in catalog)
    assert len([r for r in meetings() if "EVST 2234L" in r["lab_codes"]]) == 2
    with pytest.raises(ValueError):
        clocks("1pm-2:20pm")


def test_scoped_requirements_and_unknowns():
    for code in rules()["courses"]:
        r = review(code)
        assert r["source"]["course"] == code
        assert r["eligibility_verified"] is None
    assert review("ECON 4425", qualifications=["CPSC 3650"])["checks"] == []
    assert review("ECON 1111", year=3, qualifications=["ECON 1116"])["checks"] == [
        "outside_year", "after_exclusion", "missing_prerequisite_or_approval"]
    assert review("CPSC 4750", qualifications=["CPSC 1001"])["checks"] == [
        "missing_prerequisite_or_approval"]
    assert review("CPSC 4750", qualifications=["instructor_permission"])["checks"] == []
    assert review("CPSC 4880")["checks"] == ["resolve_prerequisite_grouping"]
    with pytest.raises(KeyError):
        review("CPSC 0000")
    with pytest.raises(ValueError):
        review("ECON 1111", year=True)
