"""Preserve original controls and refuse credit for unequal audits."""
from copy import deepcopy

import pytest

from ..campus.schema import Invalid
from . import readonly_study as study
from .study import read


def test_prior_measurements_and_original_audits():
    archive = read(study.ARCHIVE)
    controls = study.controls(study.prior.ARCHIVE)
    study.validate(archive)
    assert study.TABLE.read_text("utf8") == study.table(archive)
    assert len(list(study.rows())) == len(archive["results"]) == 8
    for row in archive["results"].values():
        assert row["controls"] == study.trial.compare_controls(controls, row)
        assert row["result"]["pass_95"] is None
        if row["evidence"]["verified"]:
            assert row["evidence"]["original_hash"] == row["evidence"]["indexed_hash"]
            altered = deepcopy(archive)
            altered["results"][f"{row['N']}-{row['exposure']}"]["evidence"]["indexed_hash"] = "changed"
            with pytest.raises(Invalid):
                study.validate(altered)
        else:
            assert not row["result"]["local_service"]
            assert not row["result"]["recovered_by_deadline"]
