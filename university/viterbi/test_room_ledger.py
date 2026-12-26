"""No conflation of expanded budget or aggregate offers with the target cohort."""
from collections import Counter

from .room_ledger import records,progress_rows,sheets,classify


def test_approved_room_sensitivity_upper_and_increment_witnesses():
    results=list(records())
    assert len(results)==len(list(progress_rows()))==126
    for method in ("flow","rest"):
        measures=Counter()
        for panel,r in results:
            if r["mode"]!=method:
                continue
            b=classify(panel,r)
            s=r["summary"]
            assert s["pass_95"] is None and not s["hard_violations"]
            assert b["matched_bound"] and s["within_memory"] and r["raw"]["status"]=="OPTIMAL"
            a=r["scores"]
            assert sum(a["budget"]["teacher_minutes"].values())==39280
            assert sum(a["budget"]["room_minutes"].values())==39280
            assert r["raw"]["candidate_s"]<=r["raw"]["seconds"]
            if not panel["increment"]:
                measures["base"]+=1
                measures["ise"]+=int(b["target_count_met"])
                measures["all"]+=int(s["threshold_met"])
                assert b["ise"]>=b["before"]
                assert sum(b["extra_per_component"].values())==0
                if panel["source"]["gap"]==15:
                    measures["rescued"]+=int(b["before"]==0 and b["ise"]>0)
                    assert "31628" in b["room_edits"]
            else:
                assert set(b["room_edits"])=={"31628","31629"}
                assert all(delta==panel["increment"] for delta in b["extra_per_component"].values())
            measures["threshold_witness"]+=int(b["attained_95_minimum"])
            measures["complete_witness"]+=int(b["attained_complete_minimum"])
            assert not a["comparison"]["lost"]
            if method=="rest":
                assert not a["comparison"]["edits"]
        assert measures==dict(base=30,ise=15,all=27,rescued=10,threshold_witness=30,complete_witness=30)


def test_all_budgets_accounted_without_merging():
    pages=sheets()
    for table in pages.values():
        assert all(len(r)==len(table[0]) for r in table)
    assert len(pages["原班额换室"])==61 and len(pages["另批增额"])==67
