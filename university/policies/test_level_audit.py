from collections import Counter

from . import evidence_union as u, level_audit as a


def test_observed_and_level_denominators():
    cases = list(a.records())
    assert len(cases) == 9
    assert sum(v["timed"] for v in cases) == 3369
    assert sum(v["direct_timed"] for v in cases) == 1859
    assert sum(v["ug_timed"] for v in cases) == 1927
    assert sum(v["direct_dated"] for v in cases) == sum(v["dated"] for v in cases) == 5
    assert all(v["direct_timed"] <= v["ug_timed"] <= v["timed"] == sum(v["levels"].values())
               and sum(v["ug_basis"].values()) == v["ug_timed"] for v in cases)
    assert len(list(a.progress_rows())) == 9
    assert all(r["level_source"] and r["source"] and r["individual_permission"] is None
               and r["enrollment_capacity"] is None for r in a.meetings() if r["ug_evidence"])


def test_different_tiers_no_fallback():
    for sid, code, expected in [
        ("caltech.edu", "Ph 001A", "ug"), ("caltech.edu", "Ma/CS 006A", "ug_review_only"),
        ("caltech.edu", "Ph 115", "mixed"), ("princeton.edu", "COS 597C", "unmatched"),
        ("wfu.edu", "MTH 105L", "ug"), ("wfu.edu", "MTH 105", "unmatched"),
        ("bu.edu", "CAS CS 506", "mixed"), ("rice.edu", "AAAS 510", "graduate_guidance"),
        ("unc.edu", "CLAS 55H", "ug"), ("unc.edu", "IDST 421I", "mixed"),
        ("unc.edu", "CLAS 720", "graduate_permission"), ("unc.edu", "GREK 901", "graduate"),
        ("virginia.edu", "KICH 1010/5101", "mixed"), ("virginia.edu", "AMST 3326", "ug"),
        ("stanford.edu", "MATH 51ACE", "ug_guidance"), ("stanford.edu", "MATH 51", "ug"),
        ("umich.edu", "MATH 115", "ug"), ("umich.edu", "EECS 203", "ug_guidance"),
    ]:
        assert a.classify(sid, code)["level"] == expected
    assert Counter(r["level"] for r in a.meetings("princeton.edu")) == {"ug": 44, "unmatched": 1}


def test_overlay_is_nonadditive():
    before = u.load("campus")
    direct, guided = a.enriched(), a.enriched(include_guidance=True)
    assert u.summary(before)["anchors_with_ug_time"] == 32
    assert u.summary(direct)["anchors_with_ug_time"] == u.summary(guided)["anchors_with_ug_time"] == 41
    for old, x, y in zip(u.select(before), u.select(direct), u.select(guided)):
        for k in ("dataset", "timed", "records", "dated", "id_count", "coverage_role", "source_example"):
            assert old[k] == x[k] == y[k]
        if x != old:
            assert x["coverage_role"] == "anchor" and old["ug_timed"] is None
            assert 0 < x["ug_timed"] <= y["ug_timed"]
    assert before == u.load("campus")
