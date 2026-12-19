"""Quick CI subset of the offline comparator and targeted relaxation checks."""
import pytest

from benchmarks.oracle import compare, exhaustive, padded_problem, run
from repair import engine


def test_seeded_oracle_smoke():
    results = run(cases=20, seed=8848)
    assert results["random_cases"] == 19
    assert results["padded_cases"] == {"time_swap": 1}
    assert results["comparisons"] == 40 and results["mismatches"] == 0
    for mode in ("linked", "direct"):
        counts = results["results"][mode]
        assert counts["OPTIMAL"] + counts["INFEASIBLE"] == 20


@pytest.mark.parametrize("pattern,expected,needs_rooms", [
    ("time_swap", (2, 2, 22, 2), False),
    ("room_chain", (1, 2, 22, 1), True),
    ("double", (1, 2, 30, 2), True),
    ("infeasible", None, False),
    ("rematch", (2, 2, 16, 2), True),
    ("large_weights", (2, 2, 22, 2), False),
])
def test_padded_staffing_disruption(monkeypatch, pattern, expected, needs_rooms):
    problem = padded_problem(pattern)
    assert exhaustive(problem) == expected
    # Only the rematch has two directly affected events that can move together.
    assert exhaustive(problem, direct=True) == (expected if pattern == "rematch" else None)
    compare(problem, direct=True)

    modes, stages = [], []
    original_model = engine._model
    original_objectives = engine._objectives

    def model(*args, **kwargs):
        modes.append(kwargs["relaxed"])
        return original_model(*args, **kwargs)

    def objectives(*args):
        for expression in original_objectives(*args):
            stages.append(1)
            yield expression

    monkeypatch.setattr(engine, "_model", model)
    monkeypatch.setattr(engine, "_objectives", objectives)
    compare(problem, direct=False)
    assert modes[0] is True
    if needs_rooms:
        # The time relaxation alone cannot certify the room-aware solution.
        assert False in modes
    if pattern == "large_weights":
        assert len(stages) > 1
