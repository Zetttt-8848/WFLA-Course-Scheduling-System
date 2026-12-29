"""One complete synthetic diagnostic per school with the imported denominator unchanged."""
from copy import deepcopy

import pytest

from ..campus.schema import Invalid
from . import calendar_diagnosis_study as study, calendar_diagnosis_progress as progress
from .study import read


def test_diagnosis_panel_and_raw_upper_bounds():
    packet = read(study.ARCHIVE)
    assert study.table(packet) == study.TABLE.read_text("utf8")
    rows = list(progress.rows())
    assert len(rows) == 41 and [r["school_id"] for r in rows] == study.task.routing.subjects()
    for item, row in zip(packet["results"], rows, strict=True):
        assert row["evidence_type"] == "synthetic" and row["pass_95"] is row["hard_violations"] is row["K"] is None
        data = study.details(item)
        assert row["N"] == item["result"]["N"] == sum(item["result"]["statuses"].values())
        assert len(data["outcomes"]) == 7
        for result in data["outcomes"].values():
            for cell in [result["overall"], *result["groups"]]:
                bounds = cell["limits"]
                if cell["K"] is not None:
                    assert cell["N"] == cell["K"] + sum(bounds[k] for k in
                                                        ("missing_path", "more_excluded", "unresolved_gap"))
                    assert bounds["raw_upper"] is None or cell["K"] <= bounds["raw_upper"]
                else:
                    assert cell["statuses"]["unresolved"] == cell["N"]
        assert all(change["pass_95"] is None for change in data["changes"].values())
    corrupt = deepcopy(packet)
    corrupt["results"][0]["result"]["limits"]["H"] += 1
    with pytest.raises(Invalid):
        study.validate(corrupt)
