"""Local source checks never upload inputs or grant schoolwide acceptance."""
from copy import deepcopy
import json

import pytest

from ..campus import fixtures as f
from ..campus.schema import Invalid
from ..exchange.workbook import export_xlsx
from . import local_routing, source_review
from .study import store


def test_duplicate_unknown_and_zero_demand():
    doc = f.joint_demo()
    doc["population"]["enrolled_count"] = 12
    doc["students"].extend([deepcopy(doc["students"][0]), dict(id="Incomplete", incomplete=True),
                            dict(id="NoRequests", requests=[], min_credits=0, no_demand_reason="co-op")])
    doc["evidence_type"] = "real_full"
    report = source_review.report(doc)
    records = report["population_and_resources"]
    assert [records[k] for k in ("enrolled_count", "N", "duplicates", "incomplete", "zero_demand",
                                  "covered_records", "unaccounted")] == [12, 5, 1, 1, 1, 6, 6]
    assert "incomplete_demand" in report["observed_gaps"]
    assert report["missing_group_fields"]["year"] == 1
    assert report["pass_95"] is None and report["formal_status"] == "unverified"
    candidate = local_routing.plan(doc)
    audit = source_review.report(doc, candidate)
    assert audit["reviewed_schedule"]["N"] == 5 and audit["reviewed_schedule"]["K"] < 5
    assert audit["reviewed_schedule"]["pass_95"] is None


def test_changed_inputs_invalid_claims_and_unspecified_census():
    doc = f.joint_demo()
    doc["population"] = {}
    record = local_routing.plan(doc)
    report = source_review.report(doc, record)
    assert "enrollment_total_unknown" in report["observed_gaps"]
    assert report["population_and_resources"]["unaccounted"] is None
    assert report["section_fields_not_stated"]["homework_minutes"] == len(doc["sections"])
    altered = deepcopy(doc)
    altered["teachers"][0]["max_minutes"] -= 1
    with pytest.raises(Invalid):
        source_review.report(altered, record)
    with pytest.raises(Invalid):
        source_review.report(doc, dict(record, pass_95=True))


def test_private_workbook_and_existing_commitments(tmp_path, capsys):
    doc = f.cross_listed()
    source, original, output = (tmp_path / name for name in ("workbook.xlsx", "initial.json", "protected.json"))
    source.write_bytes(export_xlsx(doc))
    assigned = local_routing.plan(doc)["solver"]["plan"]
    original.write_text(json.dumps(assigned), "utf8")
    protected = local_routing.plan(doc, before=assigned)
    store(output, protected)
    call = ["--input", str(source), "--before", str(original), "--record", str(output)]
    assert source_review.main(call) == 0
    text = capsys.readouterr().out
    assert doc["school_id"] not in text and "student_id" not in text and "assignments" not in text
    report = json.loads(text)
    assert report["reviewed_schedule"]["complete_loss"] == 0
    assert report["reviewed_schedule"]["K"] == protected["summary"]["K"]
    original.write_text("null", "utf8")
    with pytest.raises(SystemExit) as missing:
        source_review.main(call)
    assert missing.value.code == 2


def test_contact_field_rejected_without_echo(tmp_path, capsys):
    doc = f.joint_demo()
    doc["students"][0]["email"] = "private-address@example.invalid"
    src = tmp_path / "source.json"
    src.write_text(json.dumps(doc), "utf8")
    with pytest.raises(SystemExit) as error:
        source_review.main(["--input", str(src)])
    assert error.value.code == 2
    assert "private-address" not in capsys.readouterr().err
