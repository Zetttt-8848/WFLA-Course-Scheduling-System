"""Cross-check published percentages, overlap bounds and non-acceptance output."""

from fractions import Fraction
from itertools import product

import pytest

from . import access as a, access_report


def test_totals_and_fixed_order_fill_change():
    x = a.load()
    s = a.derive(x)
    assert s["terms"] == [
        dict(limit=850, enrolled=711, queued=30, rejected=13, union=(30, 43), rejected_only=(0, 13)),
        dict(limit=913, enrolled=838, queued=136, rejected=113, union=(179, 249), rejected_only=(43, 113)),
    ]
    assert sum(s["eot_growth"].values()) == 842 - 711
    assert s["change"]["32"] == (11, 50)
    for k, share in s["change"].items():
        start = x["berkeley"]["spring_2012"][k]
        end = x["berkeley"]["spring_2013"][k]
        assert sum(share) == 100 * (Fraction(end[1], end[0]) - Fraction(start[1], start[0]))
    assert a.rounded(179, 200, 100) == 90
    assert a.bounds(50, 63)["rejected_only"][0] + a.bounds(20, 30)["rejected_only"][0] == 23


def test_small_set_extrema_exhaustively():
    for q, r in product(range(5), repeat=2):
        counts = [(q + r - overlap, r - overlap) for overlap in range(min(q, r) + 1)]
        u, d = zip(*counts)
        assert a.bounds(q, r) == {"union": (min(u), max(u)), "rejected_only": (min(d), max(d))}


def test_chart_totals_and_response_bases():
    x = a.load()
    d = a.derive(x)
    assert d["excess"] == {"6": 107, "6b": 1, "7": 810, "7b": 9}
    assert d["coded_union_if_complete"] == (152, 161)
    assert d["chart"]["transfer"] == ((74, 160, 15, 13),)
    assert len(d["chart"]["freshman_admit"]) == 4
    assert {sum(v[2:]) for v in d["chart"]["freshman_admit"]} == {407, 408}
    for group, (n, labels) in x["ucla"]["ge_item"].items():
        # Invert the one-decimal interval directly, without rounded().
        possible = [[k for k in range(n + 1) if (2*p - 1)*n <= 2000*k < (2*p + 1)*n]
                    for p in labels]
        assert d["chart"][group] == tuple(v for v in product(*possible) if sum(v) == n)


def test_frozen_document_and_nonacceptance():
    assert access_report.DOC.read_text("utf8") == access_report.report(a.load())
    rows = list(a.progress_rows())
    assert len(rows) == 3
    assert [r["school_id"] for r in rows] == ["berkeley.edu", "berkeley.edu", "ucla.edu"]
    assert all(r["evidence_type"] == "real_partial" and r["status"] == "reference_only"
               and all(r[key] is None for key in a.NONE) for r in rows)


@pytest.mark.parametrize("action", ["promote", "omit", "queue", "inflate", "rebase", "swap"])
def test_reject_changed_inputs(action):
    x = a.load()
    if action == "promote":
        x["N"] = 913
    elif action == "omit":
        del x["berkeley"]["spring_2013"]["32"]
    elif action == "queue":
        x["berkeley"]["spring_2013"]["1A"][3] = 51
    elif action == "inflate":
        x["berkeley"]["spring_2013"]["1A"][0] = 290
    elif action == "rebase":
        x["ucla"]["tables"]["7b"][0] = 4785
    elif action == "swap":
        x["ucla"]["ge_item"]["transfer"][1][0] = 279
    with pytest.raises(ValueError):
        a.derive(x)


def test_alternate_reading_keeps_denominators():
    rows = a.load()["berkeley"]["spring_2013"]
    rows["1A"][-1] = 63
    v = a.snapshot(rows)
    assert (v["limit"], v["enrolled"], v["queued"], v["rejected"]) == (913, 838, 136, 93)
    assert v["union"] == (159, 229) and v["rejected_only"] == (23, 93)


def test_digit_control_behavior_without_source_images():
    from .access_digit import CONTROLS, TARGET, compare

    class TestImage:
        width, height, n = 900, 375, 3

        def __init__(self, f, low=40, high=90):
            self.ticks = {}
            for digit, x, _, y in (*CONTROLS, TARGET):
                ratio = {6: low, 8: high, None: f}[digit]
                self.ticks[x, y+1] = (255-ratio,)*3
                self.ticks[x, y+3] = (155,)*3

        def pixel(self, x, y):
            return self.ticks.get((x, y), (255, 255, 255))

    assert compare(TestImage(95))[0] == "8"
    assert compare(TestImage(60))[0] == "gap"
    assert compare(TestImage(30))[0] == "6"
    assert compare(TestImage(30, low=95))[0] == "overlap"
