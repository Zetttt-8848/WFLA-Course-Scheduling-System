from collections import Counter
from fractions import Fraction

import pytest

from . import ucsd_college as m
from .audit import read


def test_each_college_and_period_is_preserved():
    totals = []
    for year in m.YEARS:
        rows = m.rows(year)
        assert len(rows) == len({(u, k) for u, k, n in rows}) == 18
        totals.append(sum(n for u, k, n in rows))
    assert totals == [21369, 23046, 22676, 23805, 24810, 26590, 28127]
    entrants, colleges = Counter(), Counter()
    for u, k, n in m.rows():
        entrants[k] += n
        colleges[u] += n
    assert entrants == {m.FRESH: 5746, m.TRANSFER: 2884, m.OTHER: 19497}
    assert [colleges[u] for u in m.COLLEGES] == [4766, 4683, 4451, 4665, 4702, 4860]
    with pytest.raises(ValueError):
        m.rows(2007)


def test_never_merge_nonidentical_department_and_field_definitions():
    margins = m.margins()
    assert sum(margins["fields"].values()) == sum(margins["departments"].values()) == 28127
    assert margins["fields"]["SPECIAL/UNDECLARED"] == 4667
    assert margins["departments"]["UNDECLARED"] == 1429
    assert margins["departments"]["MATHEMATICS"] == 2336
    p = list(m.progress_rows())
    assert len(p) == 7 and p[-1]["coverage"]["math_profile_minus_review"] == -59
    assert all(r["coverage"]["academic_standing"] is None and
               r["coverage"]["college_department_cross_tab"] is None for r in p)


def test_missing_labels_and_noncomparable_populations():
    assert m.compare(m.rows(2011), 2011)["total_variation"] == "0"
    obs = m.rows() + [(None, None, 873)]
    comp = m.compare(obs)
    assert comp["missing_at_least_one"] == 873 and comp["observed_total"] == 29000
    assert Fraction(comp["total_variation"]) == Fraction(873, 29000)
    assert m.compare([(None, m.TRANSFER, 10)])["total_variation"] == "1"
    assert comp["course_feasibility"] is None
    for invalid in [[], [("Sixth", m.FRESH, 0)], [("Sixth", "Junior", 1)],
                    [("Sixth", m.FRESH, True)], [("Sixth", m.FRESH, 1)]*2]:
        with pytest.raises(ValueError):
            m.compare(invalid)


def test_corrupted_school_and_swapped_total_are_detectable():
    d = read(m.FILE)
    h = d["history"]
    h["new_transfers"]["Sixth"][1] += 1
    d["sources"]["history"]["selected_sha256"] = m.digest(h)
    with pytest.raises(ValueError, match="Across colleges"):
        m.validate(d)
    d = read(m.FILE)
    p = d["profile"]
    p["departments"]["ECONOMICS"][0], p["departments"]["MATHEMATICS"][0] = 2336, 2435
    d["sources"]["profile"]["selected_sha256"] = m.digest(p)
    with pytest.raises(ValueError, match="Rounded profile"):
        m.validate(d)


def test_year_grid_missing_categories_rejected():
    with pytest.raises(ValueError):
        m._grid("College 2006 2011 2012 2013 2014 2015 2016 10 Year")
    with pytest.raises(ValueError):
        m._number("2,34")
