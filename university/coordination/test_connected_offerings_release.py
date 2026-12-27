"""Connected and previously unsolved observations use the same blind subject."""
from copy import deepcopy

import pytest

from ..campus.schema import Invalid
from . import connected_offerings_study as study
from .study import read


def test_connected_release_controls():
    packet = read(study.ARCHIVE)
    control = read(study.earlier.ARCHIVE)
    assert study.table(packet) == study.TABLE.read_text("utf8")
    assert len(list(study.rows())) == len(packet["results"]) == 4
    for a, b in zip(control["results"], packet["results"], strict=True):
        for field in ("manifest", "input_hash", "demand"):
            assert a[field] == b[field]
        assert a["result"]["K"] == b["previous"]["K"]
        assert a["solver"] == b["previous"]["status"]
        assert b["pass_95"] is b["result"]["pass_95"] is None
        if b["result"]["K"] is not None:
            assert b["original"]["verified"] and not b["result"]["hard_violations"]
        graph = b["proposal"]["details"].get("components")
        if graph is not None:
            assert graph["after"]["count"] >= graph["before"]["count"]
            assert graph["after"]["largest"] <= graph["before"]["largest"]
            assert graph["eligible"] == graph["retained"] + graph["deferred"]
    forged = deepcopy(packet)
    forged["results"][0]["runtime_s"] += 1
    with pytest.raises(Invalid):
        study.validate(forged)
