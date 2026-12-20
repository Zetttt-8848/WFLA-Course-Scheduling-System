import json

import pytest

from .rice_cases import _parse, _validate, load, meetings, subjects, summarize
from .rice_totals import parse_limits


def test_shared_pool_not_sum_of_call_limits():
    data = {r["ref"]: r for r in meetings("CMOR")}
    a, b = data["12970"], data["13099"]
    assert a["course"] == "CMOR 420" and b["course"] == "CMOR 520"
    assert a["group_id"] == b["group_id"] == "12970+13099"
    assert a["section_max"] == b["section_max"] == a["group_max"] == b["group_max"] == 40
    assert a["ug_listed"] and b["ug_listed"] is None
    assert data["12964"]["section_max"] == 0
    assert "permission_required" in data["12964"]["flags"]
    assert data["13100"]["group_max"] == 153 and data["13100"]["section_max"] == 17
    assert data["13100"]["first"] == "2026-08-24"
    assert data["13100"]["last"] == "2026-12-04"
    assert not data["10211"]["primary"]


def test_reciprocal_evidence_and_audit():
    report = load("CMOR")
    report["details"]["13099"]["cross_list"].clear()
    with pytest.raises(ValueError, match="Unclosed"):
        _validate("CMOR", report)
    report = load("CMOR")
    report["details"]["12970"]["group_max"] = 80
    with pytest.raises(ValueError, match="Inconsistent"):
        _validate("CMOR", report)
    report = load("ECON")
    report["details"]["10022"]["meetings"][0][1] = "23:42"
    with pytest.raises(ValueError, match="differ"):
        _validate("ECON", report)
    with pytest.raises(ValueError):
        _parse("3:00PM - 4:50PM MW (3-OCT-2026 - 4-SEP-2026)")


def test_aggregate_privacy_and_distinct_alternatives():
    econ = {r["ref"]: r for r in meetings("ECON")}
    assert "12792" in econ["10022"]["other_sections"]
    assert econ["10022"]["group_id"] is None
    for subject in subjects():
        report = load(subject)
        text = json.dumps(report)
        assert "@" not in text and '"enrolled"' not in text
        assert all(set(r).isdisjoint({"numerator", "enrolled", "student", "instructor"})
                   for r in report["details"].values())
        stats = summarize(subject)
        assert stats["available_seats"] is None
        assert stats["timed_primary_sections"] == stats["with_section_max"]
        if stats["aggregate"]:
            assert stats["aggregate"]["calls"] == stats["timed_primary_sections"]
    assert summarize("CMOR")["aggregate"] == {"calls": 40, "numerator": 694, "denominator": 1252}
    assert summarize("ECON")["aggregate"] == {"calls": 47, "numerator": 1100, "denominator": 2502}


def test_permission_label_is_not_unrestricted_access():
    bs = pytest.importorskip("bs4")
    sample = """<div><b>Section Max Enrollment: </b>0 (permission required) Instructor Permission Required</div>
    <div><b>Section Enrolled: </b>27</div><div><b>Total Cross-list Enrolled: </b>78</div>
    <div><b>Enrollment data as of: </b>20-DEC-2026 3:21AM</div>"""
    assert parse_limits(bs.BeautifulSoup(sample, "html.parser")) == (27, 0, True, "20-DEC-2026 3:21AM")
