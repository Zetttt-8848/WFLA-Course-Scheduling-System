from fractions import Fraction
from itertools import product
import pytest
from . import hopkins_rules as h


def test_extrema_match_enumeration():
    values = (False,None,True)
    def possible(x):
        return (False,True) if x is None else (x,)
    for flags in product(product(values,repeat=2),repeat=3):
        report = h.department_bounds([(str(i),a,b) for i,(a,b) in enumerate(flags)],scope_complete=True)
        choices = [product(possible(a),possible(b)) for a,b in flags]
        ratios = []
        for variant in product(*choices):
            n = sum(a for a,_ in variant)
            if n:
                ratios.append(Fraction(sum(a and b for a,b in variant),n))
        if not ratios:
            assert report["status"] == "no_counted_units"
        else:
            assert Fraction(*report["min_nonempty_share"]) == min(ratios)
            assert Fraction(*report["max_nonempty_share"]) == max(ratios)
        assert report["official_compliance"] is None


def test_threshold_and_exemptions():
    units = [(str(i),True,i<3) for i in range(5)]
    assert h.department_bounds(units,scope_complete=True)["status"] == "at_or_below_for_all_variants"
    assert h.department_bounds(units[:4],scope_complete=True)["status"] == "above_for_all_variants"
    assert h.department_bounds(units[:4],scope_complete=False)["status"] == "insufficient_scope"
    assert h.department_bounds(units+[("x",None,True)],scope_complete=True)["status"] == "classification_sensitive"
    with pytest.raises(ValueError):
        h.department_bounds(units+units,scope_complete=True)
    def check(level,space,large=False):
        return h.prime_membership(level=level,department_space=space,advising_coordinated_large=large,after_six=False)
    assert check("undergraduate",True) and check("graduate",False)
    assert check("graduate",True) is False
    assert check("graduate",None) is None and check("undergraduate",False,True) is False


def test_clock_boundaries_and_morning_nesting():
    r = h.slot("TR","13:30","14:45","Lecture")
    assert r["pattern"]=="template_match" and r["prime_consensus"] is None
    assert h.slot("W","18:00","19:00")["pattern"] == "evening_boundary"
    assert h.slot("W","18:01","19:00")["pattern"] == "evening_reference"
    assert h.slot("W","08:00","08:50","Lab")["pattern"] == "weekly_section_window"
    assert h.slot("W","07:30","08:20")["inside_general_pool_hours"] is False
    assert h.nested_morning([("M","09:00","09:50"),("T","09:00","09:50"),
                             ("W","09:00","09:50"),("R","10:00","10:50")])["nesting_checks"]=={"T":True,"R":False}


def test_distinct_actual_child_keys_and_dates():
    rows = [dict(lecture="a",section=str(k),dates=["2026-09-08"],start="13:30",end="14:20")
            for k in range(11)]
    def test(records,confirmed=True):
        return h.associated_sections("a",records,association_confirmed=confirmed)["status"]
    assert test(rows) == "over_ten_same_start"
    assert test(rows,None) == "unconfirmed_link"
    assert test(rows[:10]+rows[:1]) == "no_observed_excess"
    assert test(rows[:10]+[dict(rows[10],dates=["2026-09-15"])]) == "no_observed_excess"
    assert test(rows[:10]+[dict(rows[10],start="13:45")]) == "review_hour_definition"
    assert test(rows[:10]+[dict(rows[10],dates=[])]) == "missing_dates"
    with pytest.raises(ValueError):
        test([dict(rows[0],lecture="b")])


def test_frozen_reference_is_not_compliance():
    report = h.summary()
    counts = report["counts"]
    assert report["sections"] == 1112 and report["intervals"] == 1398
    assert counts["prime_any_overlap"]-counts["prime_full_containment"] == counts["prime_boundary_dependent"]
    assert report["official_compliance"] is report["verified_department_denominators"] is None
