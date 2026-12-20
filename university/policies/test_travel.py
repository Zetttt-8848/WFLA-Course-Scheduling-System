import pytest

from .travel import review, routes


def test_advisory_only():
    items = list(routes())
    assert len(items) == 14 and len({r["school_id"] for r in items}) == 11
    assert all(r["scope_type"] == "advisory_only" and r["scope"] for r in items)
    v = review("umich.edu", "North Campus", "Central Campus", 20)
    assert v["options"][0]["gap_to_upper_minutes"] == -10
    assert v["verified_feasibility"] is None
    with pytest.raises(ValueError):
        review("umich.edu", "North Campus", "Central Campus", -5)


def test_conflicting_sources_and_directionality():
    v = review("usc.edu", "University Park", "Health Sciences", 35)
    assert {r["comparison"] for r in v["options"]} == {"within", "at_or_above"}
    assert v["verified_feasibility"] is None
    assert len(review("usc.edu", "Health Sciences", "University Park", 35)["options"]) == 1
    assert not review("mit.edu", "MIT", "Harvard", 20)["options"]
