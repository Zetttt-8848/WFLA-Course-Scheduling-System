"""The historical projection only rules out small abstract palettes."""
from copy import deepcopy

import pytest

from . import weight_results as release
from .audit import fingerprint


def test_weight_bound_release_and_ledger_are_complete():
    data = release.load()
    assert release.report(data) == release.DOCUMENT.read_text("utf8")
    assert release.limits(data, "joint") == (24, 31)
    assert release.limits(data, "bracket") == (16, 21)
    cases = list(release.progress_rows())
    assert len(cases) == len({v["scenario_id"] for v in cases}) == 16
    assert all(row["evidence_type"] == "public_simulation" and row["status"] == "observed_only"
               and all(row[k] is None for k in release.projection.UNSCORED) for row in cases)
    assert sum(c["coverage"]["improvement"] for c in cases) == 2
    assert sum(c["coverage"]["stop"] == "master_unresolved" for c in cases) == 1


def test_late_or_interrupted_proof_cannot_change_the_bound():
    data = deepcopy(release.load())
    i = 0
    for item in data["results"]:
        if item["result"]["proof"]["improvement"]:
            item["in_time"] = False
            if i == 0:
                item["elapsed_ns"] = release.study.SECONDS*10**9+1
            else:
                del item["result"], item["receipt"]
                item["error"] = "interrupted"
            i += 1
    assert i == 2
    release.confirm(data)
    assert release.limits(data, "bracket") == (15, 21)


@pytest.mark.parametrize("key", ["receipt", "B", "verifier", "prior", "scope", "claim"])
def test_broken_aggregate_or_resealed_price_is_rejected(key):
    data = release.load()
    row = data["results"][11]
    p = row["result"]["proof"]
    if key == "receipt":
        row["receipt"] = "0"*64
    elif key == "scope":
        row["case"]["scope"] = "joint"
    elif key == "claim":
        row["pass_95"] = True
    elif key == "verifier":
        p["verifier"]["lower"] -= 1
        p["verifier"]["exact"] = False
        p["verifier"]["stop"] = "nodes"
    else:
        p[key] += 1
    if key != "receipt":
        row["receipt"] = fingerprint(row["result"])
    with pytest.raises(ValueError):
        release.confirm(data)
