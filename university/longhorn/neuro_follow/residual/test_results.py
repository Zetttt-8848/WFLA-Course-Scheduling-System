"""Public artifact verification for the post-incident cohort."""

from collections import Counter
import csv

import pytest

from ....campus.runner import read
from . import BASE, TIERS
from .measures import export, summarize
from .release import ARCHIVE, load, rows
from .report import report


@pytest.fixture(scope="module")
def panels():
    return load()


def test_public_fingerprint_and_summary(panels):
    assert read(ARCHIVE)["payload"]["host"]["revision"] == "c536e272490556967117d56159cfb0beb7151d99"
    assert (BASE / "RESULTS.md").read_text("utf8") == report(panels)
    assert len(panels) == 24 and sum(p["menu"] is not None for p in panels) == 4
    assert Counter(cell["headroom"] for p in panels for cell in p["cells"]) == {0: 192, 1: 12, 8: 8, 16: 4}


def test_repeated_positions_and_inherited_comparisons(panels):
    audit = summarize(panels)
    for tier in TIERS:
        values = audit["totals"][tier]
        assert values["demand"] == 12960
        assert values["previous_K"] == 2884 and values["previous_first_service"] == 1400
        assert values["retained"] == 1484 and values["both"] == 722
        assert values["affected"] == 3416 and values["restored"] == 652 and values["earlier_unresolved"] == 2764
        assert values["assignments"] + values["earlier_unresolved"] + values["still_waiting"] == 12960
        assert values["additional"] <= values["upper_extra"] <= values["headroom"] == 140
        assert values["newly_unserved"] == values["instructor_periods_changed"] == values["hard"] == 0
        assert values["earlier_unresolved"] + values["restored"] == values["affected"]
        assert sum(audit["proof"][tier].values()) == 216
        for label, size in (("v1_first", 1484), ("v1b_all", 1484), ("v1c_residual", 2884),
                            ("earlier_first_service", 1400)):
            for metric in audit["matched"][tier, label].values():
                assert metric["before"]["n"] == metric["after"]["n"] == size
                assert label == "v1_first" or metric["worse"] == 0
        assert values["additional"] == values["upper_extra"] == values["gap"] == values["changed_people"] == 0
        assert values["proven"] == values["timely"] == 216
        assert audit["codes"][tier] == {("NOT_NEEDED", "NOT_NEEDED"): 216}
    assert audit["proof"]["locked"] == {"count": 192, "no_candidate": 24}
    assert audit["proof"]["protected"] == {"count": 192, "price": 24}
    for panel in panels:
        for cell in panel["cells"]:
            if cell["headroom"]:
                assert len(panel["menu"]["profiles"]) == 1142
                proof = cell["trials"]["protected"]["proof"]
                assert (proof["old_floor"], proof["new_floor"], proof["stock"]) == (8, 1, 8*cell["q"])
                assert (proof["new_profiles"], proof["protected_profiles"]) == (175, 8)


def test_progress_and_diagnostic_tables(panels, tmp_path):
    records = [r for p in panels for r in rows(p)]
    assert len(records) == len({(r["scenario_id"], r["run_id"]) for r in records}) == 432
    for r in records:
        a = r["coverage"]
        assert r["pass_95"] is r["instructor_load_p95"] is a["seats_verified"] is a["event_authorizations"] is None
        assert r["evidence_type"] == "public_simulation" and a["earlier_incident_totals"]
        assert r["K"] <= a["upper_K"] <= r["N"]
        assert r["K"] == a["retained"] + a["first_service"]
        assert a["proven"] == (a["timely"] and a["upper_K"] == r["K"])
        assert a["threshold_met"] == (a["timely"] and r["K"]*100 >= 95*r["N"])
    sizes = export(panels, tmp_path / "tables")
    assert sizes == dict(service=432, bounds=432, matched=432*4*8, additional=432*8)
    with (tmp_path / "tables" / "service.csv").open(encoding="utf-8-sig") as f:
        published = list(csv.DictReader(f))
    assert all(v["pass_95"] == v["seats_verified"] == v["event_authorizations"] == "" for v in published)
