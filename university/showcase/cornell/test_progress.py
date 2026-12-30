from collections import Counter
from .progress import progress_rows


def test_every_slot_pair_is_counted_once_and_no_approvals_are_inferred():
    rows = list(progress_rows())
    assert len(set(r["scenario_id"] for r in rows)) == len(rows) == 2360
    assert all(r["pass_95"] is r["N"] is r["K"] is r["hard_violations"] is None for r in rows)
    info = [r["coverage"] for r in rows]
    assert Counter(x["scope"] for x in info) == {"joint": 1684, "bracket": 676}
    assert all(x["first"] < x["second"] and x["registrations"]-x["distinct"] ==
               x["double_booked"] >= x["pairs"] > 0 for x in info)
    joint = [x for x in info if x["scope"] == "joint" and x["slots"] == 28]
    assert min(x["double_booked"] for x in joint) == 492
    assert min(joint, key=lambda x: x["pairs"])["double_booked"] == 569
