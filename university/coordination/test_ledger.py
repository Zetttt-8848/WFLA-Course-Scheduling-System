"""Validate compact public records without reading ignored local products."""
from copy import deepcopy

import pytest

from ..campus.schema import Invalid
from .ledger import ARCHIVE, replay_unit, rows, validate
from .study import read


def test_exact_progress_matrix():
    progress = list(rows())
    assert len(progress) == 88
    assert len({(r["school_id"], r["scenario_id"], r["run_id"]) for r in progress}) == 88
    assert all(r["pass_95"] is None and r["evidence_type"] == "synthetic" for r in progress)
    assert all(r["school_id"].endswith(".example") for r in progress)
    incidents = [r for r in progress if r["affected"] is not None]
    assert len(incidents) == 66
    surge = next(r for r in incidents if r["scenario_id"].endswith("demand_surge.light")
                 and r["run_id"].endswith(".coordination"))
    assert surge["status"] == "recovery_failed"
    assert surge["coverage"]["incident"]["new_K"] == 0


def test_archive_replay_and_risk():
    archive = read(ARCHIVE)
    validate(archive)
    unit = next(u for u in archive["units"] if u["name"] == "unequal.coordination")
    replay_unit(unit)
    bad = deepcopy(unit)
    bad["results"][0]["score"]["K"] += 1
    with pytest.raises(Invalid):
        replay_unit(bad)
    bad = deepcopy(archive)
    bad["units"].pop()
    with pytest.raises(Invalid):
        validate(bad)
