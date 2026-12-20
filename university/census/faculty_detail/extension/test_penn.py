import pytest

from . import penn


def test_penn_fall_home_school_reconciliation():
    d = penn.read(penn.FILE)
    assert penn.validate(d)[0]["faculty"] == 6049
    assert d["differences"] == dict(
        university_ug_minus_cds_ug=1247, university_ug_minus_cds_b2_ug=0, ira_traditional_minus_cds_ug=0,
        ira_traditional_minus_cds_b2_degree_seeking=0, university_grad_minus_cds_grad=3954,
        university_total_minus_cds_total=5201,
    )
    assert [d["facts"]["university"]["undergraduate"][k] for k in penn.UG] == [7212, 1782, 401, 1841]
    assert d["facts"]["design"]["faculty"]["lecturers"] == 126
    assert list(penn.progress_rows())[0]["status"] == "reference_only"


def test_penn_rejects_mixed_populations_and_false_school_total():
    f = penn.read(penn.FILE)["facts"]
    f["ira"]["Other Undergraduates"] = 0
    with pytest.raises(ValueError, match="IR&A"):
        penn.reconcile(f)
    f["ira"]["Other Undergraduates"] = 1247
    f["university"]["graduate"]["Weitzman School of Design"] = 711
    with pytest.raises(ValueError, match="graduate"):
        penn.reconcile(f)
    d = penn.read(penn.FILE)
    d["facts"]["design"]["Architecture"]["majors"] += 1
    with pytest.raises(ValueError, match="design"):
        penn.validate(d)
