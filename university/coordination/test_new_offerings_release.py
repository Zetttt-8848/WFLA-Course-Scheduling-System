"""The solver never uses prior control awards, hints or list order."""
from copy import deepcopy

import pytest

from ..campus.schema import Invalid
from . import fresh_study, new_offerings_study as study
from .study import read


def test_all_blind_comparisons():
    packet = read(study.ARCHIVE)
    assert study.table(packet) == study.TABLE.read_text("utf8")
    old = read(fresh_study.ARCHIVE)
    assert len(list(study.rows())) == len(packet["results"]) == 4
    for control, item in zip(old["results"], packet["results"], strict=True):
        assert control["input_hash"] != item["input_hash"]
        assert control["demand"] == item["demand"]
        assert item["comparison"]["input"] == control["input_hash"]
        assert item["comparison"]["fresh_K"] == control["result"]["K"]
        assert item["comparison"]["methods"] == control["controls"]
        assert item["pass_95"] is None and item["result"]["pass_95"] is None
        if item["result"]["K"] is not None:
            assert item["original"]["verified"] and item["result"]["hard_violations"] == 0
        if item["route"] == "constructed":
            assert item["certificate"]["full"] == item["N"]
            assert item["result"]["first_choices"] == 3 * item["N"]
            assert item["result"]["groups_below"] == 0
    altered = deepcopy(packet)
    altered["results"][0]["proposal"]["budget_s"] += 1
    with pytest.raises(Invalid):
        study.validate(altered)
