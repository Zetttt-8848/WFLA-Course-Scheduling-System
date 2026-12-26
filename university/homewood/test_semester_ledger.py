from copy import deepcopy
import pytest

from ..campus.protocol import digest
from ..campus.runner import read
from .semester import ARCHIVE, validate
from .semester_ledger import progress_rows


def test_whole_term_room_balances_are_not_enrollment():
    rows = list(progress_rows())
    assert len(rows) == len({r["scenario_id"] for r in rows}) == 192
    assert all(r["status"] == "reference_only" and "N" not in r and "K" not in r for r in rows)
    for row in rows:
        c = row["coverage"]
        assert c["extra_exact"] and c["extra_lower"] == c["extra_constructed"] == c["instantaneous_bound"]
        assert c["unassigned"] >= c["instantaneous_bound"] > 0 and not c["original_proven_maximum"]
    c = next(r["coverage"] for r in rows if r["scenario_id"] == "homewood-cleared-index-joint_lectures-normal")
    assert (c["periods"], c["keys"], c["rooms"], c["unassigned"], c["extra_lower"]) == (1641,1590,85,226,46)


def test_rehashed_unmet_budget_cannot_be_hidden():
    changed = deepcopy(read(ARCHIVE))
    changed["payload"]["results"][0]["data"]["checked"]["zero"]["missed_periods"] = 0
    changed["hash"] = digest(changed["payload"])
    with pytest.raises(ValueError):
        validate(changed)
