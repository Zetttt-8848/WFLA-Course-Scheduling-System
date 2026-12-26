from fractions import Fraction
from itertools import product

import pytest

from . import illinois_connections as m
from .audit import read


def test_published_matrix_and_missing():
    assert m.connections()["undergraduate"] == [239, 178, 268]
    assert m.connections()["graduate_professional"] == [203, 97, 15]
    assert m.connections()["row_totals"] == [685, 315]
    assert m.connections()["all"] == [442, 275, 283]
    assert m.connections("2026-2027") is None
    with pytest.raises(ValueError):
        m.connections("2027-2028")
    p = list(m.progress_rows())
    assert len(p) == 10 and all(r["evidence_type"] == "real_partial" for r in p)
    assert sum(r["coverage"]["connectedness_cells"] for r in p) == 54
    assert p[-1]["coverage"]["unknown_cells"] == len(m.ITEMS) - 2


def test_independent_closed_bounds():
    # Separate six-dimensional Cartesian product, then filter on all five margins.
    for year, r in read(m.FILE)["facts"].items():
        if year == "2026-2027":
            continue
        ans = set()
        for x in product(*[range(2 * r[k] - 1, 2 * r[k] + 2)
                           for k in "5630 5640 5650 5670 5680 5690".split()]):
            a, b, c, d, e, f = x
            if sum(x) != 2000:
                continue
            checks = dict(zip("5620 5660 5700 5710 5720".split(), [a + b + c, d + e + f, a + d, b + e, c + f]))
            if all(abs(n - r[k] * 2) <= 1 for k, n in checks.items()):
                ans.add(((a, d), (b, e), (c, f)))
        assert ans and ans == set(m.grid(r))
        ratios = [Fraction(c, a + b + c) for ((a, _), (b, _), (c, _)) in ans]
        assert m.calibration(r)["ug_conditional"]["other_college"] == {
            "low": str(min(ratios)), "high": str(max(ratios))}
    assert min(ratios) == Fraction(535, 1371) and max(ratios) == Fraction(537, 1369)


def test_mismatched_payment_units_never_rebalanced():
    d = read(m.FILE)
    row = d["facts"][m.TERM]
    assert row["6010"] == 606871 and row["6020"] == 569493
    assert m.audit(row)["observed_minus_reference_IU"] == {
        "AY_components_vs_5300": 2, "AY_summer_winter_vs_5200": -4056, "terms_all_levels_vs_6000": 0,
        "terms_ug_vs_6160": -4953, "terms_gr_prof_vs_6170": -13462, "6000_vs_6140": -18413}
    with pytest.raises(ValueError):
        m.audit(dict(row, **{"6010": row["6010"] + 1}))
    assert m.calibration(dict(row, **{"5650": 0}))["ug_conditional"] is None
    with pytest.raises(ValueError):
        m.audit(dict(row, **{"5670": None}))


def test_integrity():
    d = read(m.FILE)
    d["controls"][m.TERM]["conditional_rounding_check"]["feasible_grid_points"] += 1
    with pytest.raises(ValueError):
        m.validate(d)
    d = read(m.FILE)
    d["facts"][m.TERM]["5620"] = 100
    d["sources"]["standard"]["selected_sha256"] = m.digest(d["facts"])
    with pytest.raises(ValueError, match="Overlapping"):
        m.validate(d)


def test_parser_keeps_scope_and_precision():
    header = ",".join(m.base.HEADERS) + "\n"
    row = "2025-2026,5650,% Ugrad other college,XXX-XX-XXX-XXX,Campus Total,26.8\n"
    assert m.parse((header + row).encode())[m.TERM]["5650"] == 268
    for bad in [row + row, row.replace("26.8", "26.81"), row.replace("Campus Total", "College")]:
        with pytest.raises(ValueError):
            m.parse((header + bad).encode())
