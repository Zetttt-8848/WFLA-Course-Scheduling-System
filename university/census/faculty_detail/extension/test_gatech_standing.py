import pytest

from . import gatech_standing as m
from .audit import read


def test_ser_current_and_entry_have_different_denominators():
    s = m.standings()
    assert list(s["four_standings"].values()) == [3823, 2437, 4991, 8112]
    assert sum(s["four_standings"].values()) == 19363
    assert s["others"]["Dual Enrollment"] == 1641 and s["others"]["Transient"] == 309
    assert sum(s["four_standings"].values()) + sum(s["others"].values()) == s["total"] == 58264
    assert s["new_students"]["Beginning Freshman"] == 3511
    assert s["checks"]["new_transfer_four_levels"] == 772
    assert s["checks"]["usg_minus_campus"] == {
        "residual_vs_ug": 0, "grad_prof_resident_vs_grad": -8, "all": -8, "by_label": None}
    assert len(list(m.progress_rows())) == 3


def test_campus_comparisons_preserve_standing_disagreements():
    a = m.standings("Fall 2024")["checks"]["usg_minus_campus"]
    assert a["by_label"]["Freshman"] == 1514 and a["by_label"]["four_level_sum"] == -2
    assert (a["all"], a["residual_vs_ug"], a["grad_prof_resident_vs_grad"]) == (0, -1, 1)
    b = m.standings("Fall 2025")["checks"]["usg_minus_campus"]
    assert b["by_label"]["four_level_sum"] == 0 and b["by_label"]["Freshman"] == 1836
    assert b["by_label"]["Sophomore"] == -1639
    with pytest.raises(ValueError):
        m.standings("Summer 2025")


@pytest.mark.parametrize("table,field", [("standing", "All Others"), ("standing", "Junior"),
                                         ("level", "Lower Level"), ("new", "Transfer Senior")])
def test_independent_checks_fail_on_corruption(table, field):
    d = read(m.FILE)
    d["facts"]["Fall 2026"][table][field] += 1
    d["sources"]["Fall 2026"]["selected_sha256"] = m.digest(d["facts"]["Fall 2026"])
    with pytest.raises(ValueError):
        m.validate(d)
