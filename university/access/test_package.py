"""Raw-file replay, first access and overlapping groups."""
from copy import deepcopy
import json

import pytest

from ..campus.protocol import digest
from ..campus.runner import read
from ..campus.schema import Invalid
from .__main__ import main
from .engine import extend
from .example import example
from .package import write, verify
from .review import evaluate


def test_old_groups_and_new_access_coexist():
    doc, old = example()
    report = extend(doc, old, affected=["S00001", "S00016"])["report"]
    assert report["before"]["K"] == 3 and report["after"]["K"] == 24
    assert report["new_complete"] == 21 and report["first_service"] == 12
    assert report["before"]["zero"] == 19 and report["after"]["zero"] == 7
    assert report["after"]["one"] == report["after"]["partial"] == 3
    assert report["paired"]["joint_complete"]["peak"]["difference"]["n"] == 3
    rows = report["access_groups"]
    assert {g["axis"] for g in rows} == {"major", "major_year", "year", "discipline", "campus", "affected"}
    assert sum(x["N"] for x in rows if x["axis"] == "major") == 36
    assert sum(x["N"] for x in rows if x["axis"] == "major_year") == 36
    assert sum(x["N"] for x in rows if x["axis"] == "affected") == 2
    assert sum(x["first_service"] for x in rows if x["axis"] == "year") == 12
    assert all(x["before_zero"] >= x["after_zero"] and x["before_K"] <= x["after_K"] for x in rows)
    assert min(x["after_K"]/x["N"] for x in rows) == rows[0]["after_K"]/rows[0]["N"]


def test_explicit_empty_ranking_and_explained_exclusions():
    d, p = example()
    d["students"][0]["requests"][0]["primary"] = []
    d["students"][0]["requests"][1]["primary"] = []
    d["students"].append(deepcopy(d["students"][1]))
    d["students"].append(dict(id="OFF", requests=[], min_credits=0, no_demand_reason="off term"))
    d["population"]["enrolled_count"] += 1
    p["input_hash"] = digest(d)
    result = extend(d, p)["report"]
    assert result["after"]["N"] == 34 and result["before"]["zero_primary"] == 20
    assert result["after"]["zero_primary"] == 8
    assert result["after"]["inferred_primary_people"] == 0
    d["students"] = [d["students"][-1]]
    p.update(assignments={}, input_hash=digest(d))
    with pytest.raises(Invalid, match="No demand"):
        extend(d, p)


def test_registration_cannot_claim_new_students_or_exchange_sections():
    d, p = example()
    bad = deepcopy(p)
    bad["assignments"]["S99999"] = {}
    with pytest.raises(Invalid, match="audit"):
        evaluate(d, p, bad)
    bad = deepcopy(p)
    bad["assignments"]["S00005"]["R1"][0]["course"] = "A"
    with pytest.raises(Invalid):
        evaluate(d, p, bad)


def test_traces_replay_with_external_anchor(tmp_path, capsys):
    demo = tmp_path / "a"
    other = tmp_path / "b"
    main(["demo", "--folder", str(demo)])
    assert json.loads(capsys.readouterr().out)["after"]["K"] == 24
    args = ["--input", str(demo / "input.json"), "--prior", str(demo / "prior.json"), "--folder", str(other)]
    for action in ("extend", "verify"):
        main([action, *args])
        out = json.loads(capsys.readouterr().out)
        assert out["replayed"] and out["in_budget"] and out["pass_95"] is None
    with pytest.raises(SystemExit):
        main(["extend", *args])
    with pytest.raises(Invalid, match="Different issued"):
        verify(other, issued=demo / "plan.json")
    with pytest.raises(Invalid, match="Different original"):
        verify(other, original=demo / "manifest.json")
    p = tmp_path / "dup.json"
    p.write_text('{"x":1,"x":2}', encoding="utf8")
    with pytest.raises(SystemExit):
        main(["verify", "--folder", str(other), "--prior", str(p)])


@pytest.mark.parametrize("what", ["plan", "report", "manifest", "receipt"])
def test_tampering_even_after_updating_checksums(tmp_path, what):
    root = tmp_path / "try"
    write(root, *example())
    fn = root / (what+".json")
    changed = read(fn)
    if what == "plan":
        changed["assignments"]["S00005"].pop("R1")
    elif what == "report":
        changed["first_service"] += 1
    elif what == "manifest":
        changed["N"] -= 1
    else:
        changed["in_budget"] = False
    fn.write_text(json.dumps(changed), encoding="utf8")
    with pytest.raises(Invalid, match="integrity"):
        verify(root)
    index = read(root / "index.json")
    index["sha256"][what] = digest(changed)
    (root / "index.json").write_text(json.dumps(index), encoding="utf8")
    with pytest.raises(Invalid):
        verify(root)


def test_no_silent_approval_on_budget_or_unknown_memory(tmp_path, monkeypatch):
    import university.access.engine as engine
    monkeypatch.setattr(engine, "peak_mib", lambda: None)
    root = tmp_path / "trial"
    r = write(root, *example())
    assert r["new_complete"] == 0 and r["pass_95"] is None
    receipt = read(root / "receipt.json")
    assert not receipt["in_budget"] and receipt["status"] == "OVER_BUDGET"
