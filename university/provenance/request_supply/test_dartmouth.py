from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction

from . import dartmouth as d


def test_decimal_enumeration_independent_of_integer_inequalities():
    choices = [(b, a) for b in range(1, 1000) for a in range(10) if a < b]
    exact = [(b, a) for b, a in choices if Fraction(b - a, b) == Fraction(85, 100)]
    rounded = [(b, a) for b, a in choices
               if (Decimal(100 * (b - a)) / b).quantize(Decimal("1"), rounding=ROUND_HALF_UP) == 85]
    assert d.candidates(False) == exact == [(20, 3), (40, 6), (60, 9)]
    assert d.candidates(True) == rounded and len(rounded) == 20 and rounded[-1] == (62, 9)


def test_ties_have_no_observed_outcomes():
    assert d.priority_example() == ([10, 10, 10, 5, 0, 0], 252, [126] * 10)
    row, = d.progress_rows()
    assert row["term"] == "2025-spring" and row["status"] == "reference_only"
    assert row["evidence_type"] == "real_partial" and all(row[k] is None for k in d.NONE)
    assert d.report() == (d.HERE / "DARTMOUTH.md").read_text("utf8")
