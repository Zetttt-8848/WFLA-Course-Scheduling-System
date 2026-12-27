"""Each all-plans condition retains the previous fixed exposure and prior control."""
from copy import deepcopy

import pytest

from ..campus.schema import Invalid
from . import advance_study as study
from .study import read


def test_advance_release():
    packet = read(study.ARCHIVE)
    assert study.TABLE.read_text("utf8") == study.table(packet)
    previous = read(study.historical.ARCHIVE)
    assert len(packet["results"]) == 8
    for key, row in packet["results"].items():
        data = row["result"]
        if data is None:
            assert row["failure"]
            continue
        old = previous["results"][key]
        assert data["previous_control"] == old["prior"]
        assert data["previous_cut"] == study.digest(old["proof"])
        for kind, value in data["conditions"].items():
            given = data["fixed_exposure_upper"][kind]
            assert value["L"] == given["L"] == old["proof"]["methods"][kind]["limits"]["global_loss"]["min_unserved"]
            assert given["U"] == old["prior"]["affected"] <= value["U"]
            assert given["recovered_upper"] >= old["prior"]["recovered"]
            assert value["pass_95"] is row["pass_95"] is None
    tampered = deepcopy(packet)
    tampered["pass_95"] = True
    with pytest.raises(Invalid):
        study.validate(tampered)
