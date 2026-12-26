import os
import pytest

from . import austin, austin_cns as cns


def test_maps():
    expected = cns.summary()
    assert expected["paths"] == 9 and expected["term_breakdown"] == {"fall": 36, "spring": 36, "summer": 2}
    assert expected["slots"] == 355
    assert expected["modes"] == {"one": 185, "all": 2, "category": 168}
    assert expected["credit_variances"] == [["neuroscience", 1, "spring"]]
    assert len(cns.plans()["neuroscience"]["program_ids"]) == 2
    for label, p in cns.plans().items():
        assert label in cns.LABELS and p["program_ids"] and p["source"].startswith("https://cns.utexas.edu/")
        assert p["catalog"].startswith("https://catalog.utexas.edu/")
        assert [b["year"] for b in p["terms"] if b["season"] == "fall"] == [1, 2, 3, 4]
        for t in p["terms"]:
            for s in t["slots"]:
                assert ("category" in s) != ("codes" in s)
                assert s["line"] > 0 and s["page"] in (1, 2, 3)
    assert next(cns.progress_rows())["evidence_type"] == "real_partial"


def test_explicit_choices():
    neuro = cns.term("neuroscience", 1)
    assert neuro["units"] == "17"
    assert [s["codes"] for s in neuro["slots"]] == [
        ["C S 312"], ["M 408C", "M 408N"], ["CH 301"], ["CH 104M"], ["BIO 311C"], ["UGS 302", "UGS 303"]]
    assert not cns._has_offer({"mode": "all", "codes": ["PHY 317K", "PHY 105M"]}, {"PHY 317K"})
    assert cns._has_offer(neuro["slots"][1], {"M 408N"})
    assert not cns._has_offer(neuro["slots"][1], {"M 408D", "M 408"})
    with pytest.raises(KeyError):
        cns.term("bs", 1, "summer")
    with pytest.raises(ValueError):
        cns.term("bs", 0)


def test_edition_and_capacity_separation():
    entries = [{"unique": "00001", "course": "C S 312", "rank": "lower"}]
    tests = list(cns.matches(entries))
    assert len(tests) == 36
    assert not any(t["fully_named"] for t in tests)
    assert all(t["eligibility"] is None and t["capacity"] is None for t in tests)
    with pytest.raises(ValueError):
        list(cns.matches(entries + entries))
    assert cns._read()["excluded_checklist"]["printed"] == "2024-26"


def test_local_cns_replay():
    path = os.environ.get("WFLA_AUSTIN_PRINT")
    if not path:
        pytest.skip("Provide authorized local projection in WFLA_AUSTIN_PRINT")
    actual = cns.match_summary(austin.sections(path))
    assert actual["fully_named_terms"] == [["business", 2], ["neuroscience", 1], ["neuroscience", 3]]
    assert actual["fall_code_labels"] == 52
    assert len(actual["unobserved_labels"]) == 8
    assert actual["observed_numbers"] == 1092
