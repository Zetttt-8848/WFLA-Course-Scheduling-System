import pytest

from . import brown as br


def test_student_level_and_course_denominators():
    data = br.read(br.FILE)
    staff, courses = br.validate(data)
    assert staff["sections"] == 1242 and staff["instructional_staff"] == 1085
    assert not staff["subsections_complete"]
    assert courses["undergraduate_enrollments"] == 56214 and courses["graduate_enrollments"] == 12089
    assert courses["distinct_crn"] == 2671
    assert data["facts"]["Undergraduate"]["latest"]["Physical Sciences"] == 19991
    assert list(data["controls"]["division_crn_sum_minus_university"].values()) == [0] * 9 + [1]
    assert len(list(br.progress_rows())) == 2


def test_rejects_mixed_year_or_corrected_overlap():
    f = br.read(br.FILE)["facts"]
    f["Undergraduate"]["year_totals"][-2] += 1
    with pytest.raises(ValueError, match="student levels"):
        br.reconcile(f)
    f["Undergraduate"]["year_totals"][-2] -= 1
    f["divisions"]["2025-26"]["Humanities"]["distinct_crn"] -= 1
    with pytest.raises(ValueError, match="course share"):
        br.reconcile(f)
    f = br.read(br.FILE)["facts"]
    f["cds"]["sections"][:2] = [405, 420]
    with pytest.raises(ValueError, match="section alignment"):
        br.reconcile(f)
