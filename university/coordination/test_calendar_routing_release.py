"""One blind planning attempt, six frozen controls and one complete cohort per calendar."""
from copy import deepcopy

import pytest

from ..campus.schema import Invalid
from . import calendar_routing_study as study, calendar_routing_progress as ledger
from .study import read


def test_regression_archive_links_and_denominators():
    packet = read(study.ARCHIVE)
    assert study.TABLE.read_text("utf8") == study.table(packet)
    rows = list(ledger.rows())
    assert len(rows) == 41 and [r["school_id"] for r in rows] == study.task.subjects()
    for data, row in zip(packet["results"], rows, strict=True):
        assert row["evidence_type"] == "synthetic" and row["pass_95"] is None
        assert data["result"]["K"] == row["K"]
        if data["failure"]:
            assert row["K"] is None and row["hard_violations"] is None
            continue
        detail = study.details(data)["evidence"]
        assert row["N"] in (64, 96, 128)
        assert set(detail["controls"]) == set(study.task.ROLES)
        for ref in detail["controls"].values():
            assert ref["row"]["N"] == row["N"]
        if row["K"] is None:
            assert detail["candidate"] is None
        else:
            score = detail["candidate"]
            assert 0 <= row["K"] <= detail["eligible_full"] <= row["N"]
            assert row["hard_violations"] == 0 and row["K"] == score["K"]
            assert sum(g["N"] for g in score["groups"] if g["axis"] == "campus") == row["N"]
            assert sum(g["K"] for g in score["groups"] if g["axis"] == "year") == row["K"]
            assert sum(not g["threshold_met"] for g in score["groups"]) == row["coverage"]["groups_below"]
    corrupt = deepcopy(packet)
    corrupt["results"][0]["result"]["K"] = -1
    with pytest.raises(Invalid):
        study.validate(corrupt)
    corrupt = deepcopy(packet)
    corrupt["results"] = corrupt["results"][:-1]
    with pytest.raises(Invalid):
        study.validate(corrupt)
