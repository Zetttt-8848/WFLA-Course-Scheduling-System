from collections import Counter

import pytest

from . import vanderbilt_flow as m
from .audit import read


def test_unduplicated_all_ug_and_extra_groups():
    main, categories = Counter(), Counter()
    r = m.rows()
    assert len(r) == 27
    for unit, category, level, n in r:
        categories[category] += n
        if level is not None:
            main[level] += n
    assert [main[l] for l in m.LEVELS] == [1655, 69, 2003, 2020, 1693]
    assert categories == {"Undergraduate": 7440, m.EXCHANGE: 69, "DUS Students": 7}
    assert sum(n for u, cat, l, n in r if l is None) == 76
    assert [l for u, cat, l, n in r if u == m.CC] == ["Sophomore", "Junior"]
    assert sum(categories.values()) == 7516


def test_exchange_is_reporting_attribution_only():
    rows = m.exchange_map()
    assert [(u, v) for u, v, _ in rows] == [(u, m.AS) for u in m.HOME]
    assert sum(n for u, v, n in rows if u != v) == 27
    assert m.compare_exchange(rows)["absolute_cell_difference"] == 0
    comparison = m.compare_exchange([(u, u, n) for u, v, n in rows])
    assert comparison["absolute_cell_difference"] == 54 and comparison["course_feasibility"] is None
    assert m.compare_exchange([(None, None, 69)])["unknown_unit"] == 69
    with pytest.raises(ValueError):
        m.compare_exchange(rows + rows)


def test_nonadditive_entry_views_and_spring_anomaly():
    a = m.admit_rows("internal_transfers")
    assert (m.PE, "Spring", 4) in a
    assert sum(v for u, term, v in a if term in ("Summer", "Fall")) == 262
    assert sum(v for u, term, v in a) == 266
    assert sum(v for u, term, v in m.admit_rows("external_transfers")) == 440
    assert sum(v for u, term, v in m.admit_rows("new_freshmen")) == 1655
    with pytest.raises(ValueError):
        m.admit_rows("transfer_origin")


def test_different_status_frames_and_school_splits():
    f = read(m.FILE)["facts"]
    assert f["primary_career"] == [7469, 47, 16, 7485]
    assert f["academic_load"]["Total"] == [7435, 81, 7516]
    assert f["degrees"][m.AS] == {"B.A.": 3013, "B.S.": 1259}
    assert f["degrees"][m.CC] == {"B.A.": 6}
    assert f["nyc_separate"]["Total"] == 87
    info, = m.progress_rows()
    assert info["status"] == "reference_only" and info["coverage"]["course_enrollment_edges"] is None
    assert info["coverage"]["unduplicated_ug"] == 7516


def test_check_reports_conflicting_totals_and_controls():
    for key, unit, n in [
        ("exchange_by_teaching_school", m.AS, 68),
        ("exchange_unduplicated", m.BL, 5),
        ("academic_load", m.PE, [1391, 14, 1406]),
        ("school_summary", m.DUS, [7, 7]),
    ]:
        d = read(m.FILE)
        d["facts"][key][unit] = n
        d["sources"]["report"]["selected_sha256"] = m.digest(d["facts"])
        with pytest.raises(ValueError):
            m.validate(d)
    with pytest.raises(ValueError):
        m._nine("1 2 3 4 5 9 4 7 12")
