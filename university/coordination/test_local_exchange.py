"""Exercise anonymous workbook import and local scheduling on the same fixed population."""
from copy import deepcopy

import pytest

from ..campus import fixtures as f
from ..campus.audit import audit
from ..campus.protocol import digest
from ..campus.schema import Invalid
from ..exchange.workbook import export_xlsx, import_xlsx, summary
from . import local_routing as route


@pytest.mark.parametrize("factory", [f.joint_demo, f.cross_listed, f.concentration, f.registration_demo])
def test_private_workbook_and_round_trip(factory):
    raw = factory()
    doc = import_xlsx(export_xlsx(raw))
    assert digest(doc) == digest(raw)
    original = summary(doc)
    offered = route.plan(doc)
    verified = route.verify(doc, offered)
    assert verified["valid"] and verified["N"] == original["N"]
    assert verified["hard_violations"] == 0 and offered["pass_95"] is None
    reference = offered["solver"]["plan"]
    assert audit(raw, reference)["valid"]
    combined = route.plan(doc, before=reference)
    replay = route.verify(raw, combined, before=reference)
    assert replay["N"] == original["N"] and replay["K"] >= verified["K"]
    assert not combined["changes"]["sections"]["removed"]
    assert not combined["changes"]["students"]["complete_loss"]
    assert digest(doc) == digest(raw)


def test_private_population_and_evidence_type_are_preserved():
    raw = f.joint_demo()
    raw["population"]["enrolled_count"] = 12
    raw["students"].extend([deepcopy(raw["students"][0]), dict(id="Unclear", incomplete=True),
                            dict(id="NoCourses", requests=[], min_credits=0, no_demand_reason="co-op")])
    raw["evidence_type"] = "real_full"  # A deliberately unsupported assertion on a synthetic file.
    doc = import_xlsx(export_xlsx(raw))
    profile = summary(doc)
    assert tuple(profile[k] for k in ("N", "zero_demand", "duplicates", "unaccounted", "incomplete")) == (5, 1, 1, 6, 1)
    record = route.plan(doc)
    replay = route.verify(raw, record)
    assert replay["N"] == 5 and not replay["outcomes"]["Unclear"]["complete"]
    assert record["pass_95"] is record["summary"]["pass_95"] is None
    assert record["summary"]["status"] == profile["formal_status"] == "unverified"
    impossible = deepcopy(raw)
    impossible["rooms"][0]["capacity"] += 1
    changed = import_xlsx(export_xlsx(impossible))
    with pytest.raises(Invalid):
        route.plan(changed, before=record["solver"]["plan"])
    with pytest.raises(Invalid):
        route.verify(changed, record)
