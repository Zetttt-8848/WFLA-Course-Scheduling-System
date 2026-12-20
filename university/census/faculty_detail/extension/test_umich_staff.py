import pytest
from . import umich_staff as um


def test_all_controls_and_2026_update():
    d = um.read(um.FILE)
    assert list(um.progress_rows())[0]["term"] == "2026-11"
    assert d["facts"]["detail"][um.DETAIL[10]][:5] == [None] * 5
    assert [d["facts"]["detail"][label][-1] for label in um.DETAIL] == [
        1763, 771, 642, 0, 3176, 75, 1256, 2778, 7285, 658, 217, 8160, 207, 22, 112, 8501]
    assert [d["detail_minus_summary"][year][-1] for year in um.TERMS] == [-1, 16, -9, -44, 14, -4, 0, 0, 0, 0]
    assert um.validate(d)[0]["includes_unpaid_appointments"]


def test_breaks_if_unpublished_value_imputed_or_column_shifted():
    d = um.read(um.FILE)
    facts = d["facts"]
    facts["detail"][um.DETAIL[10]][0] = 0
    with pytest.raises(ValueError):
        um.reconcile(facts)
    facts["detail"][um.DETAIL[10]][0] = None
    facts["summary"][um.SUMMARY[2]][-1] += 1
    with pytest.raises(ValueError):
        um.reconcile(facts)
