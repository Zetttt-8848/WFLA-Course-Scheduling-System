from fractions import Fraction

import pytest

from . import wisconsin_credits as m
from .audit import read


def test_aggregate_and_independent_controls():
    a = m.rows()
    assert len(a) == len({(k, c) for k, c, n in a}) == 75
    assert all(k in m.LEVELS and type(c) is int and n > 0 for k, c, n in a)
    assert [sum(n for k, c, n in a if k == label) for label in m.LEVELS] == [4102, 9035, 10622, 13362]
    assert sum(n for k, c, n in a) == 37121 and sum(c * n for k, c, n in a) == 532234
    assert sum(n for k, c, n in a if c >= 12) == 35503
    assert sum(n for k, c, n in a if c >= 15) == 18849
    assert sum(n for k, c, n in a if c > 18) == 147 and max(c for k, c, n in a) == 22
    p, = m.progress_rows()
    assert p["coverage"]["new_freshmen"] == 8587 and p["coverage"]["freshman_standing"] == 4102
    assert p["evidence_type"] == "real_partial"


def test_full_grid_and_varying_sources():
    d = read(m.FILE)
    facts = d["facts"]
    assert sum(facts["default"]["All"].values()) == 50940
    assert [sum(len(r) for r in facts[k].values()) for k in ("default", "undergraduate")] == [207, 97]
    assert "0" not in facts["undergraduate"]["All"]
    assert facts["default"]["All"]["0"] == 7
    assert sum(len(r) for r in facts["term_and_grid"]["rows_0_17"].values()) == 173
    assert "18" not in facts["term_and_grid"]["rows_0_17"]["Senior"]
    assert facts["undergraduate"]["Senior"]["18"] == 1207


@pytest.mark.parametrize("where", ["grid", "filtered", "facts", "group"])
def test_checked_sources_are_not_interchangeable(where):
    d = read(m.FILE)["facts"]
    if where == "grid":
        d["term_and_grid"]["rows_0_17"]["Junior"]["13"] += 1
    elif where == "filtered":
        d["undergraduate"]["All"]["15"] += 1
        d["undergraduate"]["Freshman"]["15"] += 1
    elif where == "facts":
        d["facts"]["Special (Non-Degree)"] += 1
    else:
        d["default"]["Guest Student"]["3"] += 1
    with pytest.raises(ValueError):
        m.controls(d)


def test_missing_not_redistributed_or_dropped():
    key = "total_variation_over_published_histogram"
    assert m.compare(m.rows())[key] == "0"
    x = m.compare([(None, 14, 4), ("Junior", None, 3), (None, None, 2)])
    assert x[key] == "1" and x["comparison_size"] == x["either_missing"] == 9
    assert x["missing_standing"] == 6 and x["missing_credits"] == 5
    y = m.compare([*m.rows(), (None, None, 1)])
    assert Fraction(y[key]) == Fraction(1, 37122) and y["course_feasibility"] is None


def test_reject_duplicates_and_wider_inputs():
    line = "Senior,12,Undergraduate,99\n"
    for rows in [line * 2, line.replace("Undergraduate", "Graduate"), line.replace("Senior", "Guest Student")]:
        with pytest.raises(ValueError):
            m.parse((",".join(m.COLUMNS) + "\n" + rows).encode(), ug=True)
    for h in [[], [("Junior", 12, 4)]*2, [(None, 14, 0)], [("new", 4, 2)], [(None, 4.5, 20)]]:
        with pytest.raises(ValueError):
            m.compare(h)
