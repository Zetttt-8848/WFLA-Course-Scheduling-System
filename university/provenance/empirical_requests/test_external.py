"""Check integer bounds and protect the separation from target institutions."""

from decimal import Decimal, ROUND_HALF_UP

import pytest

from . import external as e
from ...baseline.replay import population


def test_external_only():
    assert "purdue.edu" not in {s["domain"] for s in population()}
    assert not hasattr(e, "progress_rows")
    assert e.DOC.read_text("utf8") == e.report()


@pytest.mark.parametrize("n,h", [(8566, 51), (8566, 62), (7646, 67), (4241, 120), (200, 2)])
def test_bounds_against_decimal_enumeration(n, h):
    possible = [k for k in range(2*n) if (Decimal(k) / n).quantize(
        Decimal(".01"), rounding=ROUND_HALF_UP) == Decimal(h)/100]
    assert e.compatible(n, h) == (min(possible), max(possible))


def test_different_denominators():
    r = e.summary()
    assert r["rows"] == 192 and r["requests"] == 43566
    assert r["losses"] - max(r["full_losses"]) == 14649
    assert r["analysis_losses"] == (5085, 5110)
    assert r["full_people"] == (4326, 4411)
    assert 55.466 < r["observed_share"] < 55.467


def test_reject_population_and_layout_errors():
    with pytest.raises(ValueError):
        e.compatible(3, 15)
    with pytest.raises(ValueError):
        e.text_pairs("Shutouts\ncourse\n42\n62\n")
    with pytest.raises(ValueError):
        e.layout_pairs([])
    with pytest.raises(ValueError):
        e.verify("AEA", b"changed source")
