"""Fast checks of the actual 102 released observations, including unsuccessful ones."""
from copy import deepcopy

import pytest

from ..campus.schema import Invalid
from . import placement_hosts as hosts, placement_ledger as ledger
from .study import read


@pytest.fixture(scope="module")
def record():
    return read(ledger.ARCHIVE)


def test_released_matrix_and_host_receipts(record):
    ledger.validate(record)
    assert ledger.table(record) == ledger.TABLE.read_text("utf8")
    hosts.verify(read(hosts.HOSTS), record)
    rows = list(ledger.rows())
    assert len(rows) == 102
    assert all(x["pass_95"] is None for x in rows)
    assert sum(x["evidence_type"] == "synthetic" for x in rows) == 24
    assert sum(x["evidence_type"] == "public_simulation" for x in rows) == 78
    assert len({(x["scenario_id"], x["run_id"]) for x in rows}) == len(rows)


def test_public_reference_and_late_large_recovery(record):
    lookup = {(x["info"]["name"], x["info"]["method"]): x["result"] for x in record["results"]}
    for method in ledger.METHODS:
        fig = lookup["fig-reference", method]
        assert fig["K"] == 880 and fig["protected"]["protected"] == 840
        assert fig["protected"]["rooms_changed"] == 2 and not fig["protected"]["protected_lost"]
        assert lookup["multi-50000-0", method]["K"] is None
        outage = lookup["multi-50000-1", method]["incident"]
        assert outage["recovered_offline"] == outage["affected"] == 150
        assert outage["recovered_by_deadline"] == 0 and not outage["all_service_tests"]
        second = lookup["multi-50000-2", method]["incident"]
        assert second["affected"] == 300 and not second["all_service_tests"]


def test_reject_changed_checkpoint_and_unreviewed_host_fields(record):
    bad = deepcopy(read(hosts.HOSTS))
    bad["observations"][0]["raw"] = "changed"
    with pytest.raises(Invalid):
        hosts.verify(bad, record)
    profile = next(iter(bad["profiles"].values()))
    with pytest.raises(Invalid):
        hosts.check_profile(dict(profile, device_identifier="not-for-release"))
