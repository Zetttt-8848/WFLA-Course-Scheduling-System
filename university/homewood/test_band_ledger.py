from collections import Counter
import pytest

from ..campus.runner import read
from ..campus.protocol import digest
from .band_ledger import ARCHIVE,PRIOR,records,progress_rows,sheets


def test_same_denominators_different_scopes_and_recovery_comparators():
    archived,prior=read(ARCHIVE),read(PRIOR)
    rows=list(records(archived,prior))
    assert Counter(x["policy"] for x in rows)=={"global":192,"protected":180,"recovery":180}
    assert sum(x["exact_global"] for x in rows if x["policy"]=="global")==174
    assert sum(x["exact_protected"] for x in rows if x["policy"]=="protected")==125
    assert sum(x["unrelated_lost"]>0 for x in rows if x["policy"]=="global" and x["closed"])==167
    assert all(100*x["recovery_ceiling"]<95*x["affected"] for x in rows if x["closed"])
    assert all(x["prior_recovered"]<=x["recovered"] for x in rows if x["policy"]=="recovery")
    assert all(not x["unrelated_lost"] for x in rows if x["policy"]!="global")
    assert all(x["target_met"] is (False if x["closed"] else None) for x in rows)
    assert all(x["missing"]<=x["prior_missing"] for x in rows if x["policy"]!="recovery")
    assert len(sheets(archived,prior)["停楼"])==541
    progress=list(progress_rows())
    assert len(progress)==552 and all(x.get(k) is None for x in progress for k in
            ("N","K","pass_95","hard_violations","affected","recovered","newly_unserved"))
    focus={x["policy"]:x for x in rows if x["scenario_id"]=="homewood-cleared-index-separate-krieger"}
    assert focus["global"]["lower_global"]==focus["global"]["missing"]==584
    assert focus["global"]["unrelated_lost"]==49 and focus["protected"]["unrelated_lost"]==0
    assert focus["protected"]["lower_protected"]==focus["protected"]["missing"]==606
    assert focus["protected"]["recovered"]==91 and focus["protected"]["recovery_ceiling"]==94
    assert not focus["protected"]["exact_global"] and not focus["global"]["exact_protected"]


@pytest.mark.parametrize("change",["exact_protected","edits","selected","lower","target_met"])
def test_rehashed_tampering_is_rejected(change):
    archive=read(ARCHIVE)
    item=next(x for x in archive["payload"]["rows"] if x["arm"]["closed"])
    policy=item["score"]["policies"]["protected"]
    if change=="selected":
        item["log"]["hashes"][item["log"]["selection"]["protected"]]="bad"
    elif change in ("exact_protected","target_met"):
        policy[change]=not policy[change]
    else:
        policy[change]+=1
    archive["hash"]=digest(archive["payload"])
    with pytest.raises(ValueError):
        list(records(archive,read(PRIOR)))
