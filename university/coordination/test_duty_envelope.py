"""Check teaching minima without freezing transferable appointments."""
import pytest

from ..campus.schema import Invalid
from . import duty_envelope as envelope, duty_envelope_cases as cases


def test_exhaustive_permission_limits():
    rows = {row["case"]: row for row in cases.exhaustive()}
    assert len(rows) == 4
    assert all(r["trials"] > r["valid"] >= r["full"] > 0 for r in rows.values())
    assert rows["only"]["minimal"] == rows["team"]["minimal"] == [[1, 60, 60]]
    assert rows["spare"]["minimal"] == [[1, 0, 0]]
    assert rows["capped"]["minimal"] == [[1, 60, 60], [2, 0, 0]]


def test_remaining_duty_room_is_considered():
    p = envelope.envelope(*cases.example("capped"))
    assert not envelope.surviving(p, (0, 60, 60))
    assert not envelope.surviving(p, (1, 59, 60))
    assert not envelope.surviving(p, (1, 60, 59))
    assert envelope.surviving(p, (1, 60, 60))
    assert envelope.surviving(p, (2, 0, 0))
    assert not envelope.surviving(p, "standby")


def test_course_time_minima_can_use_different_appointments():
    a = envelope.duty.Duty("C", "early", ("T",), "R", (("2026-09-14", 480, 540),))
    b = envelope.duty.Duty("C", "late", ("T",), "R", (("2026-09-15", 480, 570),))
    result, = envelope._fixed_part([a, b])
    assert result == ("T", 60, {}, {"2026-W38": 60})


def test_no_partial_limits():
    case = cases.example("spare")
    with pytest.raises(Invalid, match="Too many"):
        envelope.envelope(*case, limit=1)
    with pytest.raises(TimeoutError):
        envelope.envelope(*case, seconds=0)
