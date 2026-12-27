"""Check original controls, evidence isolation and miniature witness replays."""
from copy import deepcopy
import json

import pytest

from ..campus.protocol import digest, freeze
from ..campus.schema import Invalid
from . import calendar_routing as study
from . import calendar_routing_study as runner
from .new_offerings_audit import altered, enumerate_all


@pytest.mark.parametrize("name", ("lock", "empty", "blocked", "alternative", "reservation", "access0", "access1"))
def test_complete_micro_domains(name):
    doc = altered(name)
    m = freeze(doc)
    before = digest(doc)
    blind, frozen, correspondence = study.blind_input(doc, m)
    assert "published" not in blind and "published" in doc
    assert sum(len(s["options"]) for s in doc["sections"]) == correspondence["options"]
    if name == "lock":
        assert any(s.get("locked") == "only" for s in blind["sections"])
        assert [s["id"] for s in doc["sections"]] != [s["id"] for s in blind["sections"]] or any(
            [o["id"] for o in s["options"]] != [o["id"] for o in next(
                t for t in blind["sections"] if t["id"] == s["id"])["options"]] for s in doc["sections"])
    run = study.planner.execute(blind, manifest=frozen)
    archived = json.loads(json.dumps(study.certificate(run)))
    raw, checked = study.replay(blind, frozen, archived)
    evidence, loads, view = study.candidate(doc, blind, frozen, raw, checked)
    expected = enumerate_all(doc)
    assert run["summary"]["K"] == expected["K"]
    assert digest(doc) == before and run["summary"]["pass_95"] is None
    if checked:
        assert evidence["original"]["verified"] and evidence["candidate"]["K"] == expected["K"]
        delta = study.comparison(checked, checked, loads, loads, view, view)
        assert delta["lost"] == delta["gained"] == []
        unknown = delta["workload"]["instructor"]["population"]["homework_minutes"]
        assert unknown["higher"] is None and unknown["difference"]["n"] == 0
    else:
        assert evidence["candidate"] is evidence["original"] is None
        delta = None
    for label in study.ROLES:
        evidence["controls"][label] = dict(row=run["summary"], difference=delta)
    identity = dict(N=m["N"], manifest=digest(frozen), demand=m["demand_hash"])
    result = runner.rollup(evidence, archived, identity)
    assert result["K"] == expected["K"] and result["pass_95"] is None
    assert all(x["losses"] in (None, 0) for x in result["controls"].values())
    archived["roster_hash"] = "changed"
    with pytest.raises(Invalid):
        study.replay(blind, frozen, archived)


def test_non_synthetic_and_edited_sources():
    doc = altered("alternative")
    with pytest.raises(Invalid):
        study.blind_input(dict(doc, evidence_type="real_full"), freeze(dict(doc, evidence_type="real_full")))
    changed = deepcopy(doc)
    changed["students"][0]["id"] += "altered"
    with pytest.raises(Invalid):
        study.blind_input(changed, freeze(doc))
    with pytest.raises(Invalid):
        study.prepare("unregistered.example", {})


def test_frozen_controls_and_validated_index():
    # Check a registered archive and re-audit its six older solutions. No study solve is attempted.
    key = study.subjects()[0]
    checksums = study.source_checksums()
    assert runner.registration()["checksums"] == checksums
    doc, blind, m, archive, controls, _ = study.prepare(key, checksums)
    evidence, loads, view = study.candidate(doc, blind, m, dict(plan=None), None)
    study.paired_controls(doc, archive, controls, None, evidence, loads, view)
    assert list(evidence["controls"]) == list(study.ROLES)
    assert all(data["difference"] is None for data in evidence["controls"].values())
    _, rows = study.prior.stored(key)
    modified = deepcopy(archive)
    modified["normal"]["coverage"]["summary"]["K"] = -1
    with pytest.raises(Invalid):
        study.controls_match(key, modified, rows, checksums[key])
    modified["normal"].pop("published")
    with pytest.raises(Invalid):
        study.controls_match(key, modified, rows, digest([modified, rows]))
