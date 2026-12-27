"""Blind physical timetabling, fallback, and private local replay."""
from copy import deepcopy
import json

import pytest

from ..campus.choices import Instance
from ..campus.schema import Invalid
from . import new_offerings as method, new_offerings_audit as checks, new_offerings_cli as cli
from .study import read


@pytest.fixture(scope="module")
def tiny():
    return {row["name"]: row for row in checks.exhaustive()}


def test_full_micro_domain(tiny):
    assert len(tiny) == 18
    assert sum(tiny[x]["trials"] for x in checks.fresh_audit.TINY) == 408
    for row in tiny.values():
        assert row["pass_95"] is None
        assert bool(row["valid"]) == row["verified"] == (row["K"] is not None)
        if row["route"] == "constructed":
            assert row["fast_certificate"] and row["proposed"] == "CERTIFIED"
    assert tiny["alias"]["K"] == tiny["team"]["K"] == tiny["linked"]["K"] == 3
    assert tiny["lock"]["K"] == tiny["availability"]["K"] == 3
    assert tiny["short"]["K"] == tiny["reservation"]["K"] == tiny["pool"]["K"] == 2
    assert tiny["alternative"]["route"] == "joint" and tiny["alternative"]["K"] == 3
    assert tiny["empty"]["K"] == 2 and tiny["blocked"]["K"] is None
    assert tiny["directed"]["K"] == 2


def test_only_one_accessible_room_per_system(tiny):
    first, second = tiny["access0"], tiny["access1"]
    assert first["grid"] == second["grid"] and first["grid"]
    assert first["K"] == second["K"] == 3
    assert {first["route"], second["route"]} == {"constructed", "joint"}
    assert {first["proposed"], second["proposed"]} == {"CERTIFIED", "PACKAGES_INFEASIBLE"}


def test_hint_erasure_keeps_hard_locks():
    doc = checks.altered("lock")
    original = deepcopy(doc)
    blind = method.without_hints(doc)
    altered = deepcopy(doc)
    altered["published"]["S-X"] = "other"
    altered["sections"].reverse()
    for section in altered["sections"]:
        section["options"].reverse()
    assert method.without_hints(altered) == blind and "published" not in blind
    assert checks.compare(doc, blind)["published_removed"] == 2
    record = cli.solve(altered)
    assert cli.verify(altered, record)
    assert record["solver"]["plan"]["open"]["S-X"] == "only"
    assert doc == original
    shifted = deepcopy(blind)
    shifted["teachers"][0]["max_minutes"] += 1
    with pytest.raises(Invalid, match="Unauthorized"):
        checks.compare(doc, shifted)


def test_restricted_placements_match_independent_instance():
    doc = checks.altered("availability")
    selected = {"S-X": "later", "S-Y": "safe"}
    inst = Instance(doc)
    projected = method._project(inst, selected)
    fresh = Instance(doc, fixed=selected)
    assert projected.placements == fresh.placements
    assert projected.by_section == fresh.by_section
    assert projected.units == fresh.units and not inst.fixed
    assert projected.placements is not inst.placements


def test_private_files_and_redacted_console(tmp_path, capsys):
    doc = checks.altered("availability")
    raw, record = tmp_path / "input.json", tmp_path / "private.json"
    raw.write_text(json.dumps(doc), "utf8")
    options = ["--input", str(raw), "--record", str(record)]
    assert cli.main(["solve", *options]) == 0
    out = capsys.readouterr().out
    assert "P0" not in out and "T0" not in out and json.loads(out)["pass_95"] is None
    stored = read(record)
    assert cli.main(["verify", *options]) == 0
    assert json.loads(capsys.readouterr().out)["checked_schedule"]
    with pytest.raises(SystemExit) as ex:
        cli.main(["solve", *options])
    assert ex.value.code == 2 and read(record) == stored
    stored["solver"]["plan"]["assignments"]["P0"] = {}
    with pytest.raises(Invalid):
        cli.verify(doc, stored)


def test_duplicate_inputs_and_history_are_rejected(tmp_path):
    raw = tmp_path / "duplicate.json"
    raw.write_text('{"schema":"campus-1","schema":"campus-1"}', "utf8")
    with pytest.raises(Invalid, match="Duplicate"):
        cli.document(raw)
    doc = checks.altered("lock")
    doc["history"] = {}
    with pytest.raises(Invalid, match="incident repair"):
        cli.solve(doc)
    with pytest.raises(Invalid, match="single-worker"):
        method.solve(doc, workers=2)
