from copy import deepcopy
import json
import pytest
from .fixtures import capacity_demo, joint_demo, cross_listed
from .runner import peak_mib, write_run, verify_run, read, execute
from .schema import Invalid
from .diagnostics import seat_cuts


def test_new_folder_freeze_replay_and_person_checks(tmp_path):
    assert peak_mib()>0
    path=tmp_path/"test"
    before=write_run(path,capacity_demo())["summary"]
    assert before==verify_run(path)
    assert not before["threshold_met"] and before["pass_95"] is None
    with pytest.raises(FileExistsError):
        write_run(path,capacity_demo(99))
    data=read(path/"review.json")
    data["outcomes"]["S00000"]["complete"]=not data["outcomes"]["S00000"]["complete"]
    (path/"review.json").write_text(json.dumps(data),encoding="utf8")
    with pytest.raises(Invalid):
        verify_run(path)


def test_invalid_json_keys_and_unverified_self_attestation(tmp_path):
    p=tmp_path/"test.json"
    p.write_text('{"students":1,"students":2}',encoding="utf8")
    with pytest.raises(Invalid):
        read(p)
    d=joint_demo()
    d["evidence_type"]="real_full"
    d["population"]["confirmed"]=True
    d["confirmation"]={"holdout":True,"independent_review":True}
    row=execute(d)["summary"]
    assert row["status"]=="unverified" and row["pass_95"] is None


def test_cuts_are_optimistic_exclude_substitute_demand_and_count_shared_options_once():
    cut=seat_cuts(capacity_demo())
    assert (cut["K_upper"],cut["target"],cut["additional_seats_lower_bound"])==(90,95,5)
    assert cut["proved_below"]
    d=cross_listed()
    more=deepcopy(d["sections"][0]["options"][0])
    more["id"]="independent_slot"
    d["sections"][0]["options"].append(more)
    out=seat_cuts(d)
    assert out["K_upper"]==30
    assert out["cuts"][0]["forced_people"]==34
    d=joint_demo()
    d["students"][1]["requests"][0]["courses"].append("B")
    assert next(x for x in seat_cuts(d)["cuts"] if x["course"]=="A")["forced_people"]==3
