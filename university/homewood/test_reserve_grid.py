from ..campus.runner import read
from .continuity import ARCHIVE, normalized
from .reserve_grid import DESIGN, progress_rows


def test_all_v3_incidents_retained_separately():
    report = read(ARCHIVE)
    assert report["hash"] == DESIGN["prior"]
    old = {x["arm"]["scenario_id"]: x["arm"] for x in normalized(report)["rows"] if x["arm"]["closed"]}
    rows = list(progress_rows())
    assert len(rows) == 2 * len(old) == DESIGN["closures"] * 2
    assert {(x["scenario_id"], x["coverage"]["target"]) for x in rows} == {
        (tag, pct) for tag in old for pct in (95, 100)}
    for x in rows:
        assert x["status"] == "registered" and x.get("pass_95") is None
        assert old[x["scenario_id"]].items() <= x["coverage"].items()
