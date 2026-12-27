"""Release-level pair accounting without repeating timed searches."""
from copy import deepcopy

import pytest

from ..campus.schema import Invalid
from . import online_report, online_study as study
from .placement_hosts import check_profile
from .study import read


def test_complete_online_receipt_matrix_and_historical_table():
    archive = read(study.ARCHIVE)
    study.validate(archive)
    assert study.registration() == archive["registration"]
    assert online_report.TABLE.read_text("utf8") == online_report.table(archive)
    assert len(list(study.rows())) == 16
    for item in archive["results"].values():
        check_profile(dict(item["host"], coordination_sha256=archive["registration"]["source"]))
        r = item["result"]
        assert r["pass_95"] is None
        assert r["affected"] == 150 * item["exposure"]
        assert r["recovery_ceiling"] == 150
        if r["K"] is not None:
            assert not r["intact_lost"] and not r["hard_violations"]
            assert 0 <= r["recovered_offline"] <= 150
            assert r["K"] == r["N"] - r["affected"] + r["recovered_offline"]
        if not r["within_deadline"]:
            assert not r["recovered_by_deadline"] and not r["local_service"]
        if item["exposure"] == 2:
            assert not r["local_service"]


def test_incomplete_series_and_inconsistent_total_time_are_rejected():
    archive = read(study.ARCHIVE)
    altered = deepcopy(archive)
    altered["results"].pop(next(iter(altered["results"])))
    with pytest.raises(Invalid):
        study.validate(altered)
    first = next(iter(archive["results"].values()))
    first["timing"]["total_s"] = 0
    with pytest.raises(Invalid):
        study.validate(archive)
