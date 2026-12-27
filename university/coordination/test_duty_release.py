"""Published teaching certificates stay tied to original emergency awards."""
from copy import deepcopy

import pytest

from ..campus.schema import Invalid
from . import duty, duty_study as study
from .study import read


def test_eight_teaching_bounds_against_original_awards():
    packet = read(study.ARCHIVE)
    assert study.TABLE.read_text("utf8") == study.table(packet)
    prior = study.historical(study.online_study.ARCHIVE)
    assert len(packet["results"]) == 8
    for key, row in packet["results"].items():
        case = row["result"]
        earlier = prior["results"][key + "-indexed"]
        assert case["input"] == earlier["evidence"]["input"]
        assert case["receipt"] == earlier["receipt"]
        assert case["old_by_deadline"] == earlier["result"]["recovered_by_deadline"]
        proof = case["proof"]
        if proof is not None:
            for layer in duty.LAYER:
                bound = proof["layers"][layer]
                assert case["recovered"] <= bound["affected_upper"]
                assert case["K"] <= bound["overall_upper"]
                assert proof["pass_95"] is None and case["pass_95"] is None
        else:
            assert case["failure"]
    other = deepcopy(packet)
    first = next(iter(other["results"].values()))["result"]
    first["K"] += 1
    with pytest.raises(Invalid):
        study.validate(other)
