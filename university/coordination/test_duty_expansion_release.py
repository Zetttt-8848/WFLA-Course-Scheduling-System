"""No hypothetical permissions enter actual service figures."""
from copy import deepcopy

import pytest

from ..campus.schema import Invalid
from . import duty_expansion_study as study
from .study import read


def test_hypothetical_budget_grid():
    archive = read(study.ARCHIVE)
    assert study.table(archive) == study.TABLE.read_text("utf8")
    result = archive["result"]
    assert archive["registration"]["counterfactual"]
    assert result["control"] == read(study.ORIGINAL)["results"]["800-2-indexed"]["result"]
    assert result["pass_95"] is None
    cells = result["grid"]["cells"]
    assert cells[-1]["budget"] == "standby" and len(cells) == 28
    assert all(cell["pass_95"] is None for cell in cells)
    for cell in cells:
        if cell["status"] == "verified_witness":
            assert cell["recovered"] >= 285 and cell["K"] >= 760
        if cell["status"] == "upper_below_target":
            assert cell["upper"] < 285 or cell["overall_upper"] < 760
        if cell["best"] is not None:
            witness = result["witnesses"][str(cell["best"])]
            assert len(witness["withdrawn"]) + cell["K"] == 800
            assert witness["burden"]["instructor"]["n"] == len(result["original_work"])
    invalid = deepcopy(archive)
    invalid["result"]["grid"]["cells"][0]["K"] += 1
    with pytest.raises(Invalid):
        study.validate(invalid)
