import pytest

from . import umich_audit as u


def test_three_years_reconcile_three_distinct_controls():
    rows = list(u.audited_denominators())
    assert [x["NCFD"] for x in rows] == [277, 280, 339]
    assert all(x["NCFD"] + x["four_levels"] == x["undergraduate"] for x in rows)
    assert [x["undergraduate"] for x in rows] == [34454, 35358, 36945]
    assert [x["all_levels"] for x in rows] == [52855, 53488, 54181]
    assert all(x["NCFD_study_year"] is None for x in rows)
    assert len(list(u.progress_rows())) == 3


def test_fall_2026_combined_rows_include_non_candidates_once():
    new = u.rows()
    assert len(new) == 403 and new[:385] == u.original.rows()
    assert new[385:] == u.ncfd_rows()
    assert len({r[:3] for r in new}) == len(new)
    assert sum(t[-1] for t in new) == 36945
    assert {r[2] for r in new[385:]} >= {"UNKNOWN", "UNCLASSIFIED"}
    assert u.verify(reversed(new))
    assert not u.audit(new)["joint_course_requests_observed"]


def test_reject_removed_added_and_reassigned_count():
    new = list(u.rows())
    with pytest.raises(ValueError):
        u.verify(new[:-1])
    with pytest.raises(ValueError):
        u.verify(new + [new[-1]])
    new[385] = (*new[385][:3], new[385][3]+1)
    with pytest.raises(ValueError):
        u.verify(new)
    with pytest.raises(ValueError):
        u.verify(new + [("NCFD", "All", "All", 339)])


def test_separate_workload_scopes_and_location_controls():
    facts = u.read(u.FILE)["facts"]
    assert facts["card"]["tenured_tenure_track_most_schools"]["period_as_stated"] is None
    assert facts["lecturers"]["term_III"] is None
    assert facts["lecturers"]["fall"] == facts["lecturers"]["winter"] == 3
    facts["card"]["origins"]["Undergraduate"]["In-state"][2] -= 1
    with pytest.raises(ValueError, match="Origin"):
        u.controls(facts)
