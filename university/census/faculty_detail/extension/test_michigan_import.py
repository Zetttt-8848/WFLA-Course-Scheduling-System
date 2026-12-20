import json

import pytest

from . import michigan_import as mi


def test_canonical_inventory_is_independent_of_order():
    rows = mi.rows()
    assert type(rows) is tuple and len(rows) == 385
    assert sum(t[3] for t in rows) == 36606
    assert mi.verify(reversed(rows)) and mi.verify(json.loads(json.dumps(rows)))
    info = mi.audit(rows)
    assert info["academic_units"] == 15 and info["unit_field_pairs"] == 136
    assert info["study_field_labels"] == 133 and info["all_levels"] == 54181
    assert not info["joint_course_requests_observed"] and info["excluded"]["NCFD"] == 339
    assert ("SENIOR", "Engineering", "ENGINEERING: FIRST YEAR", 18) in rows
    assert all("All" not in r for r in rows)


def test_omitted_repeated_and_excluded_rows_fail():
    rows = mi.rows()
    for bad in (rows[:-1], rows + rows[:1], rows + (("NCFD", "x", "y", 339),),
                rows + (("FRESHMAN", "All", "All", 5839),), rows + (("JUNIOR", "x", "y", True),)):
        with pytest.raises(ValueError):
            mi.verify(bad)


def test_same_totals_and_cell_swap_rejected():
    rows = list(mi.rows())
    assert rows[0][:2] == rows[1][:2] and rows[0][-1] != rows[1][-1]
    a, b = rows[:2]
    rows[:2] = [(*a[:3], b[3]), (*b[:3], a[3])]
    with pytest.raises(ValueError, match="Cell"):
        mi.audit(rows)
