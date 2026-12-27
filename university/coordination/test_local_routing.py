"""The local adapter preserves the complete original timetable and occupied registrations."""
from copy import deepcopy
from itertools import product
import json

import pytest

from ..campus import fixtures as f
from ..campus.audit import audit
from ..campus.protocol import digest
from ..campus.schema import Invalid
from . import local_routing as route, new_offerings_audit as cases
from .study import read


def accepted(doc):
    header = dict(input_hash=digest(doc), open=doc["published"].copy())
    for entries in product(*cases.people_options(doc)):
        assignments = {p["id"]: row for p, row in zip(doc["students"], entries, strict=True)}
        plan = dict(header, assignments=assignments)
        outcome = audit(doc, plan)
        if outcome["valid"]:
            yield plan, outcome["K"]


def test_unseeded_original_document_and_fallback():
    for name, doc in cases.examples():
        saved = deepcopy(doc)
        expected = cases.enumerate_all(doc)
        record = route.plan(doc)
        assert doc == saved
        review = route.verify(doc, record)
        assert record["summary"]["K"] == expected["K"], name
        assert record["pass_95"] is None
        if review:
            assert review["valid"] and record["diagnostics"]["groups"] == review["groups"]
        else:
            assert not expected["valid"] and record["diagnostics"] is None


@pytest.mark.parametrize("variant", ["safe", "short", "partial"])
def test_all_protected_cases(variant):
    doc = cases.fresh_audit.miniature("short" if variant == "short" else "safe")
    if variant == "partial":
        doc["students"][0] = f.person("P0", ["X", "Y"])
    options = list(accepted(doc))
    assert len(options) >= 6
    preserved_partial = False
    for before, initial in options:
        snapshot = digest([doc, before])
        held = {s: choices for s, choices in before["assignments"].items() if choices}
        ceiling = max(k for trial, k in options if all(trial["assignments"][s] == choices
                                                        for s, choices in held.items()))
        record = route.plan(doc, before=before)
        check = route.verify(doc, record, before=before)
        assert digest([doc, before]) == snapshot
        assert initial <= check["K"] == ceiling
        assert record["solver"]["plan"]["open"] == before["open"]
        for uid, old in held.items():
            assert record["solver"]["plan"]["assignments"][uid] == old
        if variant == "partial" and "P0" in held and len(held["P0"]) == 1:
            assert not check["outcomes"]["P0"]["complete"]
            preserved_partial = True
        assert record["changes"]["students"]["complete_gain"] == ceiling - initial
        assert not record["changes"]["students"]["complete_loss"]
    assert variant != "partial" or preserved_partial


def test_protected_substitution_is_rejected():
    doc = cases.fresh_audit.miniature("short")
    base = next(p for p, k in accepted(doc) if k == 1 and p["assignments"]["P0"])
    record = route.plan(doc, before=base)
    altered = deepcopy(record)
    roster = altered["solver"]["plan"]["assignments"]
    roster["P1"], roster["P0"] = roster["P0"], roster["P1"]
    # Both are valid if earlier assignments are ignored.
    swapped = audit(doc, altered["solver"]["plan"])
    assert swapped["valid"] and swapped["K"] == record["summary"]["K"]
    altered["solver"]["completion_hash"] = digest(sorted(u for u, v in swapped["outcomes"].items()
                                                         if v["complete"]))
    with pytest.raises(Invalid, match="immutable|protected"):
        route.verify(doc, altered, before=base)
    with pytest.raises(Invalid):
        route.verify(doc, record)
    with pytest.raises(Invalid):
        route.verify(doc, record, before=next(accepted(doc))[0])
    with pytest.raises(Invalid):
        route.plan(doc, before=dict(base, input_hash="wrong"))
    with pytest.raises(Invalid):
        route.plan(dict(doc, history={}))


def test_comparison_and_tamper_detection():
    doc = cases.fresh_audit.miniature("safe")
    before, _ = next(accepted(doc))
    record = route.plan(doc)
    assert route.difference(doc, record, before=before)["students"]["complete_gain"] == 3
    with pytest.raises(Invalid):
        route.verify(dict(doc, term="other"), record)
    with pytest.raises(Invalid):
        route.verify(doc, record, before=before)
    for key in ("input", "reviewed", "baseline", "demand", "manifest", "evidence_type"):
        with pytest.raises(Invalid):
            route.verify(doc, dict(record, **{key: "forged"}))
    altered = deepcopy(record)
    altered["diagnostics"]["groups"][0]["K"] -= 1
    with pytest.raises(Invalid):
        route.verify(doc, altered)
    with pytest.raises(Invalid):
        route.verify(doc, dict(record, pass_95=True))


def test_closed_section_and_unoccupied_staff_commitment():
    doc = cases.fresh_audit.miniature("safe")
    doc["sections"][1]["required"] = False
    doc["sections"][0]["options"].append(f.option("sub", "M3", "H1", "T1", 2))
    before = dict(input_hash=digest(doc), open={"S-X": "sub"},
                  assignments={person["id"]: {} for person in doc["students"]})
    assert audit(doc, before)["valid"]
    record = route.plan(doc, before=before)
    assert record["solver"]["plan"]["open"] == {"S-X": "sub"}
    assert route.verify(doc, record, before=before)["K"] == 2
    assert record["changes"]["faculty"]["higher"] == record["changes"]["faculty"]["lower"] == 0
    # A new term has no such restrictions. This upper difference does not
    # permit opening S-Y under the prior timetable.
    assert route.plan(doc)["summary"]["K"] == 3


def test_local_files_and_aggregate_only(tmp_path, capsys):
    doc = cases.fresh_audit.miniature("safe")
    before, _ = next(accepted(doc))
    source, prior, fresh, added = (tmp_path / p for p in ("source.json", "prior.json", "new.json", "added.json"))
    source.write_text(json.dumps(doc), "utf8")
    prior.write_text(json.dumps(before), "utf8")
    old = ["--before", str(prior)]
    request = ["--input", str(source), "--record"]
    for operation, record, baseline in [("new", fresh, []), ("verify", fresh, []),
                                        ("difference", fresh, old), ("supplement", added, old),
                                        ("verify", added, old)]:
        assert route.main([operation, *request, str(record), *baseline]) == 0
        report = capsys.readouterr().out
        assert all(name not in report for name in ("P0", "T0", "General", "template", "Central", "H0"))
        assert json.loads(report)["pass_95"] is None and json.loads(report)["K"] == 3
        if baseline:
            assert json.loads(report)["complete_gain"] == 3
    initial = read(added)
    with pytest.raises(SystemExit):
        route.main(["supplement", *request, str(added), *old])
    assert read(added) == initial
    for attempted in ("null", '{"open":{},"open":{}}', '{}'):
        prior.write_text(attempted, "utf8")
        with pytest.raises(SystemExit) as failure:
            route.main(["verify", *request, str(added), *old])
        assert failure.value.code == 2
    source.write_text(json.dumps(cases.altered("blocked")), "utf8")
    assert route.main(["new", *request, str(tmp_path / "failed.json")]) == 1
    assert route.main(["verify", *request, str(tmp_path / "failed.json")]) == 1
