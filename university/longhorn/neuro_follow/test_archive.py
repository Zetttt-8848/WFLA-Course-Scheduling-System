"""Rebuild both paired contrasts and the capacity proof from the sealed aggregate archive."""

from collections import Counter
from copy import deepcopy
import csv

import pytest

from . import KEYS, original, progress_rows
from .release import load
from .review import validate_panel
from .statement import export_tables, frontier, review_all


@pytest.fixture(scope="module")
def released():
    return load()


def test_identity_across_every_stored_cohort(released):
    result = review_all(released)
    assert result["panels"] == 24 and result["original_cells"] == 216
    assert result["comparisons"] == 432 and result["complete"] == 4248
    assert result["original_N"] == 12960
    for axis in KEYS:
        effects = result["effects"]["protected", "all"][axis]
        assert effects["worse"] == 0
        assert effects["before"]["n"] == effects["after"]["n"] == 4248
    for policy in ("gaps", "all"):
        changes = result["effects"]["protected", policy]
        assert changes["peak"]["total_delta"] == 0
        assert changes["adjacent"]["total_delta"] == 0
        assert changes["long_gaps"]["worse"] == 0
        assert result["met"][policy] == 72


def test_capacity_cut_and_uniform_solution(released):
    for panel in released:
        for n in (1, 2, 3, 12, 48, 120, 10000):
            target = (95*n+99)//100
            edge = (target+2)//3
            for quota in (0, 1, 8, 16, edge-1, edge, n):
                value = frontier(panel, n, quota)
                assert value["K"] == min(3*quota, n)
                assert value["reaches_target"] == (quota >= edge)
                assert value["minimum_for_all"] == (n+2)//3
                assert sum(m for m, _ in value["blocks"]) == n
                assert value["pass_95"] is value["observed_net_quota"] is None
    broken = deepcopy(released[0])
    unit = [j for m, j in broken["cert"]["controls"][0]["protected"] if j is not None]
    broken["cert"]["conflicts"].append(unit[:2])
    with pytest.raises(ValueError, match="Competing"):
        frontier(broken, 120, 38)


def test_no_case_laundering_or_real_claims(released):
    rows = list(progress_rows())
    assert len({(r["scenario_id"], r["run_id"]) for r in rows}) == len(rows) == 576
    assert all(r["pass_95"] is r["instructor_load_p95"] is None and
               r["evidence_type"] == "public_simulation" and r["hard_violations"] == 0 for r in rows)
    counts = Counter(r["coverage"]["method"] for r in rows)
    assert counts == {"gaps": 216, "all": 216, "edge": 72, "below": 72}
    assert all(r["coverage"]["threshold_met"] == (100*r["K"] >= 95*r["N"]) for r in rows)
    changed = deepcopy(released[0])
    changed["cells"][0]["policies"]["all"]["value"]["K"] -= 1
    with pytest.raises(ValueError, match="Demand"):
        validate_panel(original()[0], changed)


def test_export_retains_n_and_unknowns(released, tmp_path):
    target = tmp_path / "tables"
    count = export_tables([released[0]], target)
    assert count["cells"] == count["later"] == 24 and count["paired"] == 18*2*8
    with (target / "cells.csv").open(encoding="utf-8-sig") as fp:
        cells = list(csv.DictReader(fp))
    with (target / "blocks.csv").open(encoding="utf-8-sig") as fp:
        blocks = list(csv.DictReader(fp))
    for r in cells:
        match = [b for b in blocks if all(b[k] == r[k] for k in ("N", "q", "method"))]
        assert sum(int(b["people"]) for b in match) == int(r["N"])
        assert sum(int(b["people"]) for b in match if b["complete"] == "True") == int(r["K"])
        assert r["authentic_pass_95"] == ""
        for b in match:
            assert bool(b["peak"]) == (b["complete"] == "True")
