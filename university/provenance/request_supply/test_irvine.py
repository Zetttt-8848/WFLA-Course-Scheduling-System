"""Distinguish printed counts from a complete, linked, executable demand record."""
from __future__ import annotations

from copy import deepcopy

import pytest

from ...campus.audit import audit
from ...campus.protocol import freeze
from . import counterexample as demo, irvine as ir, irvine_report, irvine_websoc as source


def test_published_census_keeps_every_snapshot_and_unknown_value():
    data = ir.load()
    assert irvine_report.report(data) == irvine_report.DOC.read_text("utf8")
    assert [r["date"] for r in data["observations"]] == list(ir.DATES)
    a, b, c, d = [r["overall"] for r in data["observations"]]
    assert [v["classes"] for v in (a,b,c,d)] == [62,62,62,69]
    assert sum(v["codes"] for v in (a,b,c,d)) == 773
    assert (b["max_conflicts"], c["enrollment_sum_conflicts"]) == (1,6)
    assert (c["queue_printed_sum"], c["queue_agreed_sum"]) == (92,30)
    assert (d["below"], d["negative_magnitude"], d["agreed_max_sum"], d["printed_max_sum"]) == (35,140,4600,13974)
    assert d["queue_unavailable"] == 209 and d["queue_printed_sum"] is None
    assert d["enrollment_sum_conflicts"] == 2 and d["common_combined_over_common_max"] == 4
    rows = list(ir.progress_rows())
    assert len(rows) == 4 and all(row["evidence_type"] == "real_partial" and
                                  all(row[k] is None for k in ir.NONE) for row in rows)


def mini():
    return {"CSE_77": {"rows": [[10001,"31","Lec",3,1,3,1,2,[20002],"FULL"]]},
            "CSE_95": {"rows": [[20002,"31","Lec",3,2,3,1,1,[10001],"FULL"]]}}


def test_cross_listing_repeats_caps_and_preserves_a_negative_difference():
    rows = ir._summary(ir._groups(mini()))
    assert (rows["classes"], rows["codes"], rows["agreed_max_sum"],rows["printed_max_sum"]) == (1,2,3,6)
    assert (rows["section_enrollments"],rows["request_entries"],rows["below"],rows["negative_magnitude"]) == (3,3,1,1)
    assert (rows["queue_printed_sum"], rows["queue_agreed_sum"]) == (2,1)
    bad = mini()
    bad["CSE_95"]["rows"][0][3] = 4
    changed = ir._summary(ir._groups(bad))
    assert changed["max_conflicts"] == 1 and changed["agreed_max_groups"] == 0


@pytest.mark.parametrize("index, value", [(0,10001), (1,"41"), (2,"Lab"), (8,[99999]),
                                         (8,[10001,10001]), (6,-1), (7,True)])
def test_damaged_rows_are_rejected(index, value):
    bad = mini()
    bad["CSE_95"]["rows"][0][index] = value
    with pytest.raises(ValueError):
        ir._groups(bad)


@pytest.mark.parametrize("key,value", [("queue_printed_sum",0), ("codes",208), ("below",34)])
def test_mismatched_aggregate_or_false_zero_is_rejected(key, value):
    data = ir.load()
    data["observations"][-1]["overall"][key] = value
    with pytest.raises(ValueError):
        ir.validate(data)


def test_read_columns_and_reject_unaccounted_rows():
    header = "Code Type Sec Units Instructor Time Place Final Max Enr WL Req Rstr Books Web Status".split()
    vals = ["10001","Lec","A","3","x<br>y","M","Z","","3","1 / 3","n/a","2","","","","FULL"]
    html = "<table>"
    for row in [["CSE 31"],header,vals,["(same as 20002 other)"]]:
        html += "<tr>"+"".join("<td>"+s+"</td>" for s in row)+"</tr>"
    lines = source.tablet(html+"</table>")
    assert source.scan(lines,"CSE_77",1)["rows"][0][3:9] == [3,1,3,None,2,[20002]]
    with pytest.raises(ValueError):
        source.scan(lines,"CSE_77",2)
    with pytest.raises(ValueError):
        source.scan(lines[:-1],"CSE_77",1)


def test_constructed_pair_has_two_distinct_exact_optima():
    a,b = demo.verify_pair(solve=True)
    assert a["observation"] == b["observation"] and a["alternatives"] == b["alternatives"] == 9
    assert a["K"] == 19 and b["K"] == 18
    assert all(x["evidence_type"] == "synthetic" and x["pass_95"] is None for x in demo.progress_rows())


def test_demand_substitution_or_double_use_of_a_seat_fails():
    left, right = map(demo.instance, demo.SCENARIOS)
    old = freeze(left)
    assert not audit(right,demo.allocate(right,18,19),old)["valid"]
    plan = deepcopy(demo.allocate(left,18,19))
    plan["assignments"]["S00"]["R2"] = deepcopy(plan["assignments"]["S18"]["R2"])
    check = audit(left,plan,old)
    assert not check["valid"] and check["hard_violations"] > 0
