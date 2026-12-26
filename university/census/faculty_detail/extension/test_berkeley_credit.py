from copy import deepcopy
from fractions import Fraction

import pytest

from . import berkeley_credit as m
from .audit import read


def test_exact_scope_not_headcounts():
    s = list(m.progress_rows())[0]["coverage"]
    assert len(m.examples()) == 10 and len(m.examples(include_graduate=True)) == 11
    assert s["ug_course_listings"] == 13 and s["ug_course_teaching_roles"] == 14
    assert s["ug_course_enrollments"] == 1326 and s["ug_course_sch"] == 4118
    assert s["ug_enrollments_other_department_credit"] == 488
    assert s["ug_sch_other_department_credit"] == 1451
    assert s["unique_staff"] is None and s["students_by_home_unit"] is None


def test_ug_credit_ledger_balances():
    x = m.examples()
    for key, expected in [("credited_units", [7, 1141, 3378]), ("listing_units", [13, 1326, 4118])]:
        obs = [sum(Fraction(r[i]) for item in x if item[key] for r in item[key].values()) for i in range(3)]
        assert obs == expected
    assert [y["credited_units"] for y in x if y["pay_roles_pct"] is None] == [None] * 3
    assert x[-1]["listing_units"][m.CRP] == ["1", "12", "48"]
    assert x[-1]["flows"] is None


def test_team_and_crosslisting():
    x = m.examples(include_graduate=True)
    assert x[5]["credited_units"] == {m.MCB: ["1/3", "152", "456"], m.PMB: ["2/3", "304", "912"]}
    assert x[6]["credited_units"] == {m.LA: ["1", "52", "156"]}
    assert x[7]["credited_units"] == {"Chemistry": ["1/2", "25", "100"], m.MCB: ["1/2", "176", "704"]}
    assert x[3]["credited_units"][m.EPS] == ["1/2", "1", "1"]
    assert x[3]["listings"][0]["level"] == "graduate"


def test_team_nondefault_minutes_and_pay():
    case = [{"unit": "A", "number": "1", "enrollments": 10, "sch": 30}]
    d = m.allocate(case, [{"A": None, "B": None}, {"B": 60, "C": 40}], contact_minutes=[30, 90])
    assert d["credited_units"] == {"A": ["1/4", "5/2", "15/2"], "B": ["9/20", "9/2", "27/2"],
                                   "C": ["3/10", "3", "9"]}
    assert m.allocate(case, [{}])["credited_units"] == {"A": ["1", "10", "30"]}
    assert m.allocate(case, None)["credited_units"] is None


def test_reject_unsupported_distributions():
    case = m.examples()[0]["listings"]
    for roles in [[{"X": 88, "Y": 10}], [{"X": None, "Y": None}], [], [None], [{"A": False}]]:
        with pytest.raises(ValueError):
            m.allocate(case, roles)
    for minutes in [[1, 2], [0], [True], []]:
        with pytest.raises(ValueError):
            m.allocate(case, [{}], contact_minutes=minutes)
    with pytest.raises(ValueError):
        m.allocate(case * 2, [{}])


def test_source_and_ledger_integrity():
    d = read(m.FILE)
    changed = deepcopy(d)
    changed["ledgers"][2]["flows"][0]["values"][1] = "1"
    with pytest.raises(ValueError):
        m.validate(changed)
    d["facts"][0]["listings"][0]["sch"] += 1
    with pytest.raises(ValueError):
        m.validate(d)
