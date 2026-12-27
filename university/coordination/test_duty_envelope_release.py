"""Compare each projected system with its earlier control and every offered cap."""
from copy import deepcopy

import pytest

from ..campus.schema import Invalid
from . import duty_envelope_study as study
from .study import read


def test_unchanged_original_controls_and_all_112_cells():
    packet = read(study.ARCHIVE)
    assert study.table(packet) == study.TABLE.read_text("utf8")
    previous, bounds, _ = study.controls()
    assert sum(len(r["result"]["cells"]) for r in packet["results"]) == 112
    for row in packet["results"]:
        data = row["result"]
        n = data["N"]
        older = previous["results"][f"{n}-2-indexed"]
        assert data["receipt"] == older["receipt"]
        assert data["original_K"] == older["result"]["K"]
        assert data["original_recovered"] == older["result"]["recovered_offline"]
        assert data["input"] == bounds["results"][f"{n}-2"]["result"]["input"]
        assert all(c["pass_95"] is None for c in data["cells"])
        for c in data["cells"]:
            if c["status"] == "witness":
                assert data["witnesses"][c["witness"]]["verified"]
            if c["status"] == "excluded":
                assert c["eligible"] == 0
    altered = deepcopy(packet)
    altered["results"][0]["result"]["cells"][0]["status"] = "approved"
    with pytest.raises(Invalid):
        study.validate(altered)
