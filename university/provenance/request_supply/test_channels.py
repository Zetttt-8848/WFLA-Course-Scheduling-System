"""Document counts are separate from feasibility measurements."""

from __future__ import annotations

from collections import Counter
from copy import deepcopy

import pytest

from . import channel_report, channels as m


def test_exact_cohort_replay_and_no_outcomes():
    data = m.load()
    rows = list(m.progress_rows())
    assert len(rows) == 41
    assert {r["school_id"] for r in rows} == {s["domain"] for s in m.population()}
    assert channel_report.report(data) == channel_report.DOC.read_text("utf8")
    assert all(r["evidence_type"] == "real_partial" and r["status"] == "reference_only"
               and r["coverage"]["complete_request_archive_verified"] is False
               and all(r[k] is None for k in m.NONE) for r in rows)
    assert Counter(r["coverage"]["stage"] for r in rows) == {
        "request": 7, "queue": 12, "eligibility": 8, "decision": 5, "capacity": 6, "section": 3,
    }


def test_queries_counts_and_empty_bucket_are_retained():
    data = m.load()
    schools = data["campuses"]
    assert sum(sum(s["headings"]) for s in schools.values()) == 1372
    assert sum(s["distinct"] for s in schools.values()) == 1102
    assert sum(s["origin"] == "batch" for s in schools.values()) == 35
    assert schools["unc.edu"]["headings"] == [4, 0, 8]
    for domain in schools:
        queries = m.query_groups(data, domain)
        assert [len(g) for g in queries] == [3, 3, 2]
        assert all("{" not in s and s.startswith("site:" + domain + " ") for g in queries for s in g)


def test_fragments_count_as_headings_but_match_the_same_document():
    base = "https://example.edu/archive.pdf"
    a, b = base + "#page=1", base + "#page=2"
    assert m.heading_summary([[a, a], [b, a], []], base + "#page=12") == {
        "headings": [1, 2, 0], "distinct": 2, "origin": "batch",
    }
    assert m.heading_summary([[a], [], []], "https://example.edu/other.pdf")["origin"] == "followup"
    with pytest.raises(ValueError):
        m.heading_summary([[a], ["incomplete text"], []], base)


@pytest.mark.parametrize("field,wrong", [
    ("url", "https://registrar.mit.edu.invalid/file.pdf"),
    ("url", "https://mit.edu/files#page=3"),
    ("url", "https://" + "example.edu" + "@" + "mit.edu/file"),  # userinfo on a trusted host
    ("url", "https://mit.edu/guide.pdf#page=0"),
    ("headings", [True, 2, 13]),
    ("headings", [0, 14, 1]),
    ("distinct", 100),
    ("signal", "[bad](https://example.edu/)"),
    ("kind", "request_roster"),
    ("pass_95", True),
])
def test_changed_scope_or_unsafe_input_rejected(field, wrong):
    data = deepcopy(m.load())
    data["campuses"]["mit.edu"][field] = wrong
    with pytest.raises(ValueError):
        m.validate(data)


def test_missing_campus_or_fabricated_acceptance_rejected():
    data = m.load()
    del data["campuses"]["uci.edu"]
    with pytest.raises(ValueError):
        m.validate(data)
    for key, value in (("status", "passed"), ("evidence_type", "real_complete"), ("N", 20)):
        with pytest.raises(ValueError):
            m.validate({**m.load(), key: value})


def test_snapshot_ids_and_widths_may_not_be_substituted():
    data = m.load()
    tables = data["mit"]["dictionary"]
    assert sum(len(t["fields"]) for t in tables.values()) == 34
    assert tables["em_student_subject_choices"]["fields"]["PRIMARY_SECTION"] == "VARCHAR2(25)"
    assert tables["em_enrollment_caps_snapshot"]["fields"]["SECTION"] == "VARCHAR2(3)"
    assert tables["wtw_subject_section"]["fields"]["SECTION_ID"] == "VARCHAR2(12)"
    q = tables["em_student_waitlist_hist"]["fields"]
    q["STUDENT_REQUEST_ID"] = q.pop("WAITLIST_REQUEST_ID")
    with pytest.raises(ValueError):
        m.validate(data)


def test_selected_types_empty_width_and_change_detection():
    tag = "<tr><td>K</td><td>Note</td><td>DATE</td><td></td></tr>"
    number = "<tr><td>CAP</td><td>Note</td><td>NUMBER</td><td>5</td></tr>"
    expected = {"K": "DATE", "CAP": "NUMBER(5)"}
    assert m.selected_types(tag + number, expected) == expected
    for changed in (tag + tag + number, tag, tag + number.replace("5", "4"), number):
        with pytest.raises(ValueError):
            m.selected_types(changed, expected)
