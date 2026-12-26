from collections import Counter

import pytest

from ..campus.protocol import digest
from ..campus.runner import read
from .continuity import ARCHIVE, DESIGN
from .recovery_ledger import MEASURES, confirm, progress_rows, records, sheets


def test_room_only_counts():
    report = read(ARCHIVE)
    rows = list(records(report))
    assert len(rows) == DESIGN["normal"] + 4 * DESIGN["closures"]
    assert len({(r["scenario_id"], r["policy"]) for r in rows}) == len(rows)
    totals = Counter(x["policy"] for x in rows)
    assert totals == {"global": 192, "local": 180, "withdrawn": 180, "protected": 180}
    by = {x["scenario_id"]: x for x in rows if not x["closed"]}
    for name, expected in (("separate", (2026, 515, 455, 446)), ("joint_lectures", (1641, 226, 187, 185))):
        r = by[f"homewood-cleared-index-{name}-normal"]
        assert (r["requested"], r["prior_missing"], r["missing"], r["lower"]) == expected
        assert r["affected"] is None and r["target_met"] is None
    for r in rows:
        assert all(r[k] >= 0 for k in MEASURES)
        assert r["gap"] >= 0 and r["exact_global"] == (r["gap"] == 0)
    entries = list(progress_rows())
    assert len(entries) == len(rows)
    for p, r in zip(entries, rows, strict=True):
        assert p["coverage"]["assignment_hash"] == r["assignment_hash"]
        assert all(p.get(k) is None for k in ("N", "K", "pass_95", "hard_violations", "affected",
                                                "recovered", "newly_unserved"))
    book = sheets(report)
    assert len(book["常态"]) == 13 and len(book["停楼"]) == 721
    local = [x for x in rows if x["policy"] == "local"]
    assert all(100 * (x["affected"] - x["no_local_option"]) < 95 * x["affected"] for x in local)
    assert sum(x["exact_global"] for x in rows if x["policy"] == "global") == 6
    assert sum(x["unrelated_lost"] > 0 for x in rows if x["closed"] and x["policy"] == "global") == 143


def test_decision_and_edits_not_trusted():
    scenario = dict(affected=100, recovered=95, unrelated_lost=0, unrelated_moved=0, newly_placed=3,
                    edits=103, target_met=True)
    confirm(scenario, DESIGN["targets"])
    for updates in (dict(recovered=94), dict(edits=100), dict(unrelated_lost=1, edits=104),
                    dict(unrelated_moved=1, edits=104), dict(target_met=False)):
        with pytest.raises(ValueError):
            confirm(scenario | updates, DESIGN["targets"])
    report = read(ARCHIVE)
    chosen = next(x for x in report["payload"]["rows"] if x["arm"]["closed"])
    chosen["score"]["policies"]["global"]["edits"] += 1
    report["hash"] = digest(report["payload"])
    with pytest.raises(ValueError, match="target"):
        list(records(report))
