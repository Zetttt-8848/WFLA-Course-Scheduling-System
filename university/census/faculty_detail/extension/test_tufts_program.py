from collections import Counter
from itertools import product

import pytest

from . import tufts_program as m
from .audit import read


def test_disjoint_class_table_keeps_extra_and_continuing_first_year():
    rows = m.rows()
    total, levels, sources = Counter(), Counter(), Counter()
    for unit, level, status, n in rows:
        total[unit] += n
        levels[level] += n
        sources[status] += n
    assert len(rows) == 56 and sum(levels.values()) == 7156
    assert [levels[k] for k in m.LEVELS] == [1799, 12, 1772, 1682, 1700, 81]
    assert levels[None] == 110
    assert [sources[c] for c in m.COLUMNS[:-1]] == [6686, 162, 124, 146, 38]
    assert [total[u] for u in m.DEGREE] == [5113, 256, 367, 1310]
    assert total[m.NON] == 55 and total[m.PRE] == 23 and total[m.POST] == 7
    assert (m.DUAL, "5th Year", "sponsored_off_campus_full_time", 5) in rows


def test_all_cells_with_blank_preserved():
    rows = m.rows(include_blank=True)
    assert len(rows) == len({r[:-1] for r in rows}) == 135
    assert sum(n is None for _, _, _, n in rows) == 79
    assert (m.BA, "First-year", "campus_transfer", None) in rows
    assert (m.BA, "Continuing First-year", "campus_transfer", 1) in rows


def test_independent_small_enumeration_of_nonidentified_transfer_splits():
    combos = list(m.possible_transfer_splits(m.BA))
    expected = {v for v in product(range(2), range(82), range(34)) if sum(v) == 8}
    assert {tuple(pt for _, _, pt in variant) for variant in combos} == expected
    assert len(combos) == 17
    for variant in combos:
        assert sum(ft for _, ft, _ in variant) == 107
        assert [ft + pt for _, ft, pt in variant] == [1, 81, 33]
    result = m.transfer_bounds()
    for u in m.DEGREE:
        possible = list(m.possible_transfer_splits(u))
        if u != m.BA:
            assert len(possible) == 1 and result[u]["conditional_pt"] == 0
        for cls, summary in result[u]["part_time_by_standing"].items():
            values = {pt for option in possible for label, _, pt in option if label == cls}
            assert [min(values), max(values)] == summary["part_time"]
    with pytest.raises(ValueError):
        list(m.possible_transfer_splits(m.OTHER))


def test_historical_panels_and_boundaries_distinct():
    records = list(m.progress_rows())
    assert [p["coverage"]["bachelors_seeking"] for p in records] == [5825, 6043, 6618, 6732, 6791, 7046]
    assert all("local_ug_table" not in p["coverage"] for p in records[:-1])
    assert records[-1]["coverage"]["minus_ipeds_ug"] == 30
    assert records[-1]["coverage"]["unresolved_after_premed"] == 7
    assert all(p["status"] == "reference_only" for p in records)


def test_independent_crosschecks_even_with_fresh_digest():
    for index in range(3):
        d = read(m.FILE)
        f = d["facts"]
        if index == 0:
            f["classes"][m.DUAL]["Junior"][2] = 1
        elif index == 1:
            f["history"]["Full-Time"][m.BFA][-1] += 1
        else:
            f["scope"]["smfa_postbac_ipeds_level"] = "graduate"
        d["sources"]["factbook"]["selected_sha256"] = m.digest(f)
        with pytest.raises(ValueError):
            m.validate(d)
