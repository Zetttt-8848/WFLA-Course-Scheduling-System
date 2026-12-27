"""Appointment identifiers, actual meetings and roster movements are separate."""
import pytest

from ..campus.schema import Invalid
from . import physical_changes as model, physical_changes_cases as cases


@pytest.fixture(scope="module")
def examples():
    return cases.exercises()


def test_equivalent_id_is_not_an_actual_move(examples):
    x = examples["copied"]
    assert x["sections"]["different_ids"] == x["sections"]["id_only"] == 1
    assert x["sections"]["physical"]["unique"] == 0
    assert not x["students"]["all"]["unique"] and x["students"]["id_only_exposure"] == 2
    assert not x["faculty"]["changes"]["unique"]
    assert examples["missing"] is None
    assert not examples["original"]["sections"]["different_ids"]


def test_actual_physical_dimensions(examples):
    for example, field in (("retimed", "clock"), ("nearby", "room"),
                           ("remote", "building"), ("replacement", "team"), ("larger", "capacity")):
        x = examples[example]
        assert x["sections"]["physical"]["counts"][field] == 1
        assert x["students"]["all"]["counts"][field] == x["students"]["all"]["unique"] == 2
        assert x["students"]["all"]["counts"]["linked"] == 0
    assert not examples["nearby"]["sections"]["physical"]["counts"]["building"]
    assert examples["remote"]["sections"]["physical"]["counts"]["campus"] == 1
    assert examples["larger"]["sections"]["seat_delta"] == 1


def test_redistribution_of_teaching(examples):
    change = examples["replacement"]["faculty"]
    assert change["higher"] == change["lower"] == 1
    assert change["before_minutes"] == change["after_minutes"]
    assert change["changes"]["unique"] == 2


def test_equal_size_roster_exchange(examples):
    row = examples["linked"]
    assert row["sections"]["rebalanced"] == row["sections"]["roster"] == 2
    assert row["sections"]["occupancy"] == row["sections"]["changed_positions"] == 0
    assert row["students"]["all"]["counts"]["linked"] == row["students"]["all"]["unique"] == 2
    assert row["students"]["peers_only"] == row["students"]["all"]["counts"]["room"] == 2
    assert row["students"]["distinct_with_peers"] == 4
    assert row["students"]["added"] == row["students"]["removed"] == 2
    assert not row["students"]["all"]["counts"]["calendar"]
    assert row["faculty"]["changes"]["counts"]["roster"] == 2


def test_closure_preserves_students_as_losses(examples):
    x = examples["closed"]
    assert x["sections"]["closed"] == 1 and not x["sections"]["opened"]
    assert x["students"]["N"] == x["students"]["complete_loss"] == x["students"]["removed"] == 2
    assert not x["students"]["continuing"]["unique"]
    assert x["faculty"]["lower"] == 1 and x["faculty"]["after_minutes"] == 0


def test_require_same_input():
    with pytest.raises(Invalid, match="systems differ"):
        model.compare(cases.example()["original"], cases.paired_sections()[0])
