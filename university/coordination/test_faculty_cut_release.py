"""Each capacity relaxation must dominate its independently checked control."""
from copy import deepcopy

import pytest

from ..campus.schema import Invalid
from . import faculty_cut_study as study
from .study import read


def test_frozen_faculty_bounds():
    packet = read(study.ARCHIVE)
    assert study.table(packet) == study.TABLE.read_text("utf8")
    historical = read(study.online_study.ARCHIVE)
    assert len(packet["results"]) == 8
    for key, row in packet["results"].items():
        prior = historical["results"][key + "-indexed"]
        old = row["prior"]
        assert old["receipt"] == prior["receipt"]
        assert old["recovered"] == prior["result"]["recovered_offline"]
        assert old["old_by_deadline"] == prior["result"]["recovered_by_deadline"]
        assert row["pass_95"] is None
        if not row["proof"]:
            assert row["failure"]
            continue
        for membership in row["proof"]["methods"].values():
            limits = membership["limits"]
            assert limits["overall_upper"] >= old["K"]
            assert limits["affected_upper"] >= old["recovered"]
            assert membership["proof"]["deficit"] == limits["global_loss"]["closures_at_least"]
    fake = deepcopy(packet)
    fake["results"]["800-2"]["prior"]["K"] -= 1
    with pytest.raises(Invalid):
        study.validate(fake)
