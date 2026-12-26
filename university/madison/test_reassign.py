"""Campaign-level and per-person regression, including the negative load result."""
import json

import pytest

from .ledger import ARCHIVE,records,progress_rows
from .reassign import original,panel


def test_room_only_campaign_does_not_count_shell_passes():
    rows=list(progress_rows())
    assert len(rows)==18 and all(r["pass_95"] is None and not r["hard_violations"] for r in rows)
    assert all(r["K"]*100<95*r["N"] and r["K"]>=r["coverage"]["previous"] for r in rows)
    items=list(records())
    assert sum(not r["evidence"]["guard"] for _,_,r in items)==2
    assert all(not r["evidence"]["both_improved"] for _,_,r in items)
    assert {r["evidence"]["K"] for c,a,r in items if c["id"]=="walk-heavy"}=={760,820}


def test_replay_original_and_first_reassigned_result():
    c,base,first,old,protected=next(original())
    case,arm,item=next(records())
    assert case==c and arm=="same-building"
    v=panel(base,first,old,protected,arm,item=item)["evidence"]
    assert (v["previous"],v["K"],v["upper"])==(840,880,880)
    assert len(v["gains"])==40 and not v["affected_existing"]
    assert {r["section"] for r in v["moved"]}=={"F006","F178"}


def test_an_extra_beneficiary_is_not_accepted(tmp_path):
    lines=ARCHIVE.read_text("utf8").splitlines()
    item=json.loads(lines[0])
    item["evidence"]["gains"].append("unobserved")
    lines[0]=json.dumps(item)
    path=tmp_path/"wrong.jsonl"
    path.write_text("\n".join(lines),encoding="utf8")
    with pytest.raises(ValueError,match="change ledger"):
        next(records(path))
