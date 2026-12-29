"""All comparisons retain their original denominators and unavailable assignments."""
from copy import deepcopy

import pytest

from ..campus.schema import Invalid
from . import physical_changes_study as study
from .study import read


def test_complete_matrix():
    packet = read(study.ARCHIVE)
    assert study.table(packet) == study.TABLE.read_text("utf8")
    assert sum(len(s["result"]["rows"]) for s in packet["results"]) == 60
    for row in packet["results"]:
        item = row["result"]
        for r in item["rows"]:
            before, after = (item["evidence"][r[k]] for k in ("left", "right"))
            x = r["changes"]
            if x is None:
                assert before["K"] is None or after["K"] is None
                continue
            assert x["pass_95"] is None
            assert x["sections"]["physical"]["unique"] + x["sections"]["id_only"] == x["sections"]["different_ids"]
            assert x["students"]["N"] == item["N"]
            assert x["students"]["all"]["unique"] <= x["students"]["distinct_with_peers"] <= item["N"]
            assert x["students"]["complete_gain"] - x["students"]["complete_loss"] == after["K"] - before["K"]
            assert study.compare.backward(study.compare.backward(x)) == x
    forged = deepcopy(packet)
    forged["results"][0]["result"]["rows"][0]["changes"]["students"]["N"] += 1
    with pytest.raises(Invalid):
        study.validate(forged)
