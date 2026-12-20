import pytest

from . import yale_majors as ym


def test_dual_majors_and_crosslisted_credit():
    d = ym.read(ym.FILE)
    results = list(ym.progress_rows())
    assert len(results) == 3
    assert [r["coverage"]["major_records"] for r in results] == [3967, 3843, 3855]
    assert all(r["coverage"]["distinct_students"] is None and
               not r["coverage"]["separate_level_counts"] for r in results)
    f = d["facts"]["CSV"]["2026"]
    assert f["Engineering"]["Computer Science"] == 364
    assert f["Social Sciences"]["Economics"] == 888
    assert [r["Computer Science & Psychology"] for r in f.values()
            if "Computer Science & Psychology" in r] == [11, 11]
    assert len(d["checks"]["2026"]["multi_division_labels"]) == 20
    assert d["checks"]["2026"]["department_label_count"] == 99


def test_totals_cannot_hide_bad_cross_listing():
    d = ym.read(ym.FILE)
    f = d["facts"]["CSV"]["2026"]
    f["Engineering"]["Computer Science & Psychology"] += 2
    f["Engineering"]["Computer Science"] -= 2
    with pytest.raises(ValueError, match="uneven"):
        ym.reconcile(f, d["facts"]["PDF"]["2026"])


def test_missing_cell_cannot_be_imputed():
    raw = b"Year,Division,Department,Gender,Majors\n2026,Engineering,Foo,Women,4\n"
    with pytest.raises(ValueError, match="Unpaired"):
        ym.from_csv(raw)
    with pytest.raises(ValueError, match="half"):
        ym.halves("1.25")
