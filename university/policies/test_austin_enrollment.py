"""Regression checks. Original inputs are optional, privately held projections."""
import os
from collections import Counter

import pytest

from . import austin, austin_hb, austin_enrollment as en


def test_label_counts():
    assert en.summary()["ug_labeled_groups"] == 610
    assert Counter(en._labels().values()) == {"at_least_100": 164, "up_to_35": 446}
    rows = list(en.stated())
    assert [x["stated_total"] for x in rows] == [100, 50, 50]
    assert len({u for x in rows for u in x["numbers"]}) == 11
    assert [x["indexed_only"] for x in rows] == [False, False, True]
    assert all(x["remaining"] is x["closing_limit"] is x["observed_status"] is None for x in rows)
    vectors = list(en.discussion_scenarios())
    assert len({tuple(sorted(v.items())) for v in vectors}) == 15
    for v in vectors:
        assert sum(v.values()) == 100 and Counter(v.values()) == {16: 2, 17: 4}
        assert sorted(v) == rows[0]["numbers"]


def gate(u="69070", course="UGS 303", population="first_year", period="april",
         status="open", in_access_period=True, **kwargs):
    return en.signature_gate(dict(unique=u, course=course), population=population, period=period,
                             in_access_period=in_access_period, status=status, **kwargs)


def test_first_year_rules_and_lack_of_live_data():
    result = gate()
    assert result["route"] == "request_only"
    assert result["observed_status"] is result["remaining"] is None
    assert gate(status=None)["route"] == "review"
    assert gate(status="open_reserved")["route"] == "review"
    assert gate(status="open_reserved", advisor_reserved=False)["route"] == "blocked"
    assert gate(status="open_reserved", advisor_reserved=True)["route"] == "request_only"
    assert gate(in_access_period=False)["route"] == "blocked"
    assert gate(period="summer", attending_orientation=False)["route"] == "blocked"
    assert gate(period="summer", attending_orientation=True)["route"] == "request_only"
    assert gate("67380", "UGS 302")["route"] == "blocked"
    assert gate("67380", "UGS 302", population="new_transfer")["route"] == "request_only"
    assert gate("67955")["review"] == ["retain_program_gate:tip_scholars"]
    for status in ("closed", "canceled", "waitlisted", "waitlisted_reserved"):
        assert gate(status=status)["route"] == "blocked"
    for value in ("reserved", "unspecified", 0):
        with pytest.raises(ValueError):
            gate(status=value)


def test_continuing_route_only():
    office = gate(population="continuing")
    assert office["route"] == "review" and office["office_open_303_choices"] == 3
    assert gate(population="continuing", period="summer")["route"] == "blocked"
    assert gate(population="continuing", status="open_reserved", advisor_reserved=True)["route"] == "blocked"
    assert gate("67410", "UGS 302", population="continuing")["route"] == "blocked"
    assert "separate_transfer_only_route_not_assessed" in gate(population="continuing_transfer")["review"]


def test_original_sources():
    p, h = os.getenv("WFLA_AUSTIN_PRINT"), os.getenv("WFLA_AUSTIN_HB")
    if not p or not h:
        pytest.skip("Set WFLA_AUSTIN_PRINT and WFLA_AUSTIN_HB")
    rows, docs = austin.sections(p), austin_hb.sections(h)
    assert en.verify(rows, docs)
    lookup = {x["unique"]: x for x in en.formats(rows)}
    assert lookup["67410"]["format_description"] == "up_to_35"
    assert lookup["69000"]["signature_discussion_typical"] == 17
    assert lookup["69000"]["closing_limit"] is None
    assert lookup["51545"]["format_description"] == "at_least_100"
    with pytest.raises(ValueError):
        en.verify(rows, [r for r in docs if r["unique"] != "68574"])
