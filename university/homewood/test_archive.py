from copy import deepcopy
import os
import pytest

from ..campus.protocol import digest
from .experiment import ARCHIVE,read,validate
from .ledger import progress_rows
from .review import panels,amendments


def test_full_matrix_does_not_claim_personal_results_or_real_supply():
    report=read(ARCHIVE)
    evidence=validate(report)
    rows=list(progress_rows())
    assert len(rows)==len(evidence["results"])==68
    assert all(all(m not in r for m in ("K","N","pass_95","affected","recovered")) for r in rows)
    assert {t["requested_seat_minutes"] for t in evidence["overview"].values()}=={77070330}
    assert [r["summary"]["peak_missing"] for r in evidence["results"] if not r["arm"]["closed"]]==[71,68,47,44]
    assert all(r["summary"]["worst"]["date"]=="2026-10-28" for r in evidence["results"] if not r["arm"]["closed"])
    corrupted=deepcopy(report)
    corrupted["evidence"]["results"][0]["summary"]["worst"]["required"]-=1
    corrupted["report_hash"]=digest(corrupted["evidence"])
    with pytest.raises(ValueError,match="witness"):
        validate(corrupted)


def test_amendments_keep_both_prior_and_corrected_inventories():
    cells=list(panels())
    assert len({v["scenario_id"] for v,_ in cells})==len(cells)==192
    assert {(p["capacity"],p["rooms"],p["seats"]) for p,_ in cells if not p["closed"]}=={
        ("index",85,4748),("lower",85,4742),("quarantine",80,4579)}
    assert all(all(q["building"]!=p["closed"] and not q["renovation_notice"] for q in rooms)
               for p,rooms in cells)


@pytest.mark.skipif(not os.getenv("WFLA_JHU_OBSERVATIONS"),reason="Local frozen course observations needed")
def test_corrected_keys_have_no_recorded_cancellation():
    items,info=amendments(os.environ["WFLA_JHU_OBSERVATIONS"])
    assert info["held"]==20 and info["canceled"]==1 and info["unresolved"]==19
    assert {k:len(v) for k,v in items.items()}=={"cleared":1590,"pending_included":1609}
    assert not any((r["course"],r["section"])==("EN.601.280","01") for v in items.values() for r in v)
    assert sum(bool(r.get("co_listed")) for r in items["pending_included"])==2
