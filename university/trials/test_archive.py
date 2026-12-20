"""Integrity, frozen populations, scope and tamper checks for fixed profile cases."""
from copy import deepcopy
import pytest
from .archive import stored,observations,DIRECTORY,validate_index
from .registry import schools
from .run import incidents,normal_methods
from ..campus.schema import Invalid
from ..campus.protocol import SPEC


def test_development_integrity_and_incident_gate():
    for key in schools("development"):
        payload,rows=stored(key)
        assert len(rows)==len(list(normal_methods()))+len(incidents())*len(SPEC["repairs"])
        before=payload["registration"]["frozen"]["N"]
        assert all(row.get("pass_95") is None for row in rows)
        for item in rows:
            c=item["coverage"]
            if item["status"]=="skipped":
                assert item.get("K") is None
                continue
            assert item["N"]==before+c.get("new_N",0)
            if item["K"] is not None:
                assert item["hard_violations"]==0 and 0<=item["K"]<=item["N"]
            if c.get("combined_threshold"):
                assert c["threshold_met"] and c["recovery_ok"] and c["within_change_limit"]
                assert not item["newly_unserved"] and 100*item["K"]>=95*item["N"]
                if item["affected"]:
                    assert 100*item["recovered"]>=95*item["affected"]


def test_reconstruct_one_whole_calendar_and_paired_counterfactuals():
    data,expected=stored("illinois.edu")
    panel=list(observations(data))
    assert validate_index("illinois.edu",[row for row,_ in panel])==expected
    key=next((r,x) for r,x in panel if r["coverage"]["method"]=="balanced-1-1")
    assert key[0]["K"]==72 and key[0]["N"]==128 and key[0]["pass_95"] is None
    assert key[1]["compared"]["coverage"]["student"]["common"]<=72
    victims={}
    for row,details in panel:
        if "change" in details:
            delta=details["change"]
            assert victims.setdefault(row["scenario_id"],delta["affected_ids"])==delta["affected_ids"]


def test_mutations_cannot_become_certificates(tmp_path):
    src,rows=stored("mit.edu")
    file=DIRECTORY/"mit.edu.json"
    (tmp_path/file.name).write_text(file.read_text("utf-8").replace('"pass_95":null','"pass_95":true',1),
                                    encoding="utf-8")
    with pytest.raises(Invalid):
        stored("mit.edu",tmp_path)
    for mutate in (lambda d:d["normal"].pop("decomposed"),
                   lambda d:d["normal"]["published"]["summary"].update(K=99999),
                   lambda d:d["events"].pop("compound.heavy"),
                   lambda d:d["registration"]["frozen"].update(N=1)):
        changed=deepcopy(src)
        mutate(changed)
        with pytest.raises(Invalid):
            next(observations(changed))
    with pytest.raises(Invalid):
        validate_index("mit.edu",rows[:-1])
