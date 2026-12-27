"""Versioned public records cannot be overwritten with subsequent simulations."""
from collections import Counter

import pytest

from .audit import Rejected
from .priced_ledger import progress_rows, reviewed, REPORT, table
from .run import seal, save


def test_receipts_and_independent_status_are_reflected_in_reporting():
    archive = reviewed()
    assert table(archive) == REPORT.read_text("utf8")
    rows = list(progress_rows())
    assert len(rows) == 1053 and len({(r["scenario_id"],r["run_id"]) for r in rows}) == len(rows)
    assert all(r["pass_95"] is r["N"] is r["K"] is None and r["evidence_type"] == "public_simulation"
               for r in rows)
    assert all(r["coverage"]["all_exact"] and r["coverage"]["within_limits"] for r in rows)
    assert Counter(bool(r["coverage"]["contested_components"]) for r in rows) == {True:14, False:1039}
    efforts = [r["coverage"] for r in rows if r["scenario_id"].startswith("building/")
               and r["run_id"].endswith(".campus")]
    assert len(efforts) == 41
    assert sum(d["blocks"]-d["moved"] for d in efforts) == 644
    assert sum(d["delivered_min"] for d in efforts) == 4_017_905
    assert sum(d["contest_rows"] for d in efforts) == 2577


def test_even_resealed_changes_are_detected(tmp_path):
    archive = reviewed()
    trial = next(p for t in archive["trials"] for p in t["plans"] if p["stages"])
    trial["stages"][0]["movement"]["lower"] -= 1
    target = tmp_path / "wrong-proof.json"
    save(target, seal(archive))
    with pytest.raises(Rejected):
        reviewed(target)
