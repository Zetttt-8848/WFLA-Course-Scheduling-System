import csv

import pytest

from .evidence_index import _tables, _write_csv, build, load, progress_rows, select, summary


def test_rebuild_from_independent_scope_sources():
    data = load()
    assert build() == data
    assert summary(data)["schools_beyond_examples"] == 14
    assert len(select(data)) == 62
    assert len({s["school_id"] for s in data["schools"]}) == 41
    assert all(s["official_all_ug_section_count"] is s["actual_seat_availability"] is None
               for s in data["schools"])
    assert sum(s["sample_intervals"] for s in data["schools"]) == 104
    assert sum(s["weekly_templates"] for s in data["schools"]) == 1884


def test_scope_filters_preserve_gaps_and_denominators():
    data = load()
    assert {r["school_id"] for r in select(data, required=["ug_dated"])} == {
        "berkeley.edu", "cornell.edu", "illinois.edu", "rice.edu"}
    assert [r["dataset"] for r in select(data, required=["joint_clock_room_limit"])] == [
        "berkeley-eecs"]
    assert len(select(data, school="rice.edu", required=["dated_limit"])) == 3
    assert len(select(data, school="rice.edu", extent="broad")) == 1
    # UCSD has an observed sample clock and separate CSE limits. No joining across them.
    assert select(data, school="ucsd.edu", required=["class_limit"])
    assert not select(data, school="ucsd.edu", required=["class_limit", "timed"])
    assert select(data, dataset="caltech-roster")[0]["ug_timed"] is None
    assert select(data, dataset="northwestern-six")[0]["timed"] == 2525
    with pytest.raises(ValueError):
        select(data, required=["actual_seat_availability"])


def test_public_simulations_and_progress_are_disjoint(tmp_path):
    data = load()
    assert {r["school_id"] for r in data["simulations"]} == {
        "gatech.edu", "rice.edu", "illinois.edu"}
    assert all(s["evidence_type"] == "public_simulation" for s in data["simulations"])
    progress = list(progress_rows())
    assert len(progress) == 41
    assert all(s["status"] == "reference_only" and not s.get("N") for s in progress)
    sheets = _tables(data, select(data, school="rice.edu"))
    assert len(sheets["局部仿真"]) == 2
    assert len(sheets["条件筛选"]) == 6
    path = tmp_path / "rows.csv"
    _write_csv(path, [["example"], ["=A1"]])
    with path.open(encoding="utf-8-sig", newline="") as stream:
        assert list(csv.reader(stream))[1] == ["'=A1"]
