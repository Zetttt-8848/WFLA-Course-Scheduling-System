from collections import Counter

import pytest

from . import berkeley_bio as m
from . import berkeley_sections as b


def test_enrollment_edges_and_discrepancies():
    d = m.read(m.FILE)
    assert len(m.validate(d)) == len(list(m.progress_rows())) == 1
    rows = list(m.class_rows())
    assert len(rows) == len({r["class_number"] for r in rows}) == 53
    assert Counter(r["kind"] for r in rows) == {"LEC": 2, "LAB": 24, "DIS": 27}
    assert all(r["closed"] and r["effective_capacity"] is None for r in rows)
    assert all(r["open"] + r["enrolled"] == r["limit"] for r in rows)
    assert all(r["limit"] == 0 and r["open"] < 0 for r in rows if r["kind"] == "LAB")
    cohorts = d["controls"]["courses"]
    assert cohorts[m.A]["child_totals"] == {"open": 2, "enrolled": 808, "limit": 810, "waitlisted": 0, "waitlist_limit": 100}
    assert cohorts[m.L]["child_totals"] == {"open": -671, "enrolled": 671, "limit": 0, "waitlisted": 0, "waitlist_limit": 96}
    assert cohorts[m.L]["child_sum_minus_parent"]["limit"] == -672
    assert d["controls"]["cross_course_intersection"] is None
    assert d["controls"]["weekly_component_clashes_not_student_counts"] == 27
    assert d["controls"]["unweighted_component_pairs"] == 648
    opts = list(m.linked_options())
    assert len(opts) == 51 and all(t["actual_student_intersection"] is None for t in opts)
    d["facts"][m.A + " associated"][0]["enrolled"] += 1
    with pytest.raises(ValueError):
        m.controls(d["facts"])


def test_child_dates_are_independent_of_parent():
    rows = {r["class_number"]: r for r in m.class_rows()}
    dates = {k: (r["meetings"][0]["first"], r["meetings"][0]["last"]) for k, r in rows.items()}
    assert dates["21762"] == ("2026-01-26", "2026-04-24")
    assert dates["21754"] == dates["21746"] == dates["21727"] == ("2026-01-20", "2026-05-08")
    assert sum(pair == (None, None) for pair in dates.values()) == 49
    assert rows["21762"]["open"] == -27 and rows["21762"]["enrolled"] == 27
    d = m.read(m.FILE)
    d["facts"][m.L + " sample"]["meetings"][0]["start"] += 1
    with pytest.raises(ValueError):
        m.controls(d["facts"])


def test_directed_corequisite_and_term_reservation_do_not_authorize_registration():
    def screen(course, status, date, n=2):
        out = m.registration_checks(course, on_date=date, attended_terms=n, bio_1a_status=status, chemistry_approved=True)
        assert out["snapshot_enrollment_closed"] and out["registration_authorized"] is None
        return out
    assert not screen(m.A, "none", "2026-01-26")["blocked"]
    assert screen(m.L, "waitlisted", "2026-01-25")["blocked"] == ["reserved_for_terms_3_8",
                                                                    "bio_1a_prior_or_concurrent_required"]
    assert not screen(m.L, "prior_completed", "2026-01-25", 3)["blocked"]
    assert not screen(m.L, "enrolled", "2026-01-26")["blocked"]
    assert screen(m.L, "unknown", "2026-01-26")["unknown"] == ["bio_1a_not_confirmed"]
    with pytest.raises(ValueError):
        screen(m.L, "enrolled", "2027-01-26")
    with pytest.raises(ValueError):
        screen(m.L, "enrolled", "2026-01-26", True)


def test_parser_failures_and_unconfirmed_times():
    assert b.clock("12:01 am") == 1 and b.clock("12:01 pm") == 721
    assert b.meeting("Mo, Th", "8:00 am - 8:59 am", "Room")["days"] == "MR"
    with pytest.raises(ValueError):
        b.clock("11:30")
    with pytest.raises(ValueError):
        b.meeting("Mo", "08:30 am - 08:59 am", "", "May 08, 2026 - Jan 20, 2026")
    with pytest.raises(ValueError):
        m.weekly_clash({"meetings": []}, {"meetings": []})
    with pytest.raises(ValueError):
        b.html("https://unrelated.example/sections/associated/123")
