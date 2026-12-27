"""Publication checks on aggregates only, without a network connection."""
import pytest

from ..campus.runner import read
from .release import (ARCHIVE, PAIRS, DOC, load, cuts, progress_rows, reconcile)
from .report import table


def test_scope_and_reporting():
    data, paired = load()
    assert cuts(data,"joint") == (24,33)
    assert cuts(data,"bracket") == (15,21)
    assert table(data, paired) == DOC.read_text("utf8")
    view = list(progress_rows())
    assert len(view) == len({(r["run_id"],r["scenario_id"]) for r in view}) == 72
    assert all(r["evidence_type"] == "public_simulation" and all(r[k] is None
               for k in ("N","K","pass_95","hard_violations")) for r in view)
    assert paired["between_objectives"]["joint/20"]["any"] == dict(
        people=22051, prior=759, after=746, gained=123, lost=110)
    assert paired["without_other_levels"]["people/20"]["any"] == dict(
        people=14811, prior=558, after=474, gained=513, lost=429)


@pytest.mark.parametrize("case", ["net", "group", "institutional"])
def test_bad_margins(case):
    data, cross = read(ARCHIVE), read(PAIRS)
    row = cross["paired"]["between_objectives"]["joint/20"]
    if case == "net":
        row["any"]["lost"] -= 1
    elif case == "group":
        row["8+"]["lost"] -= 1
        row["8+"]["gained"] -= 1
    else:
        cross["pass_95"] = True
    with pytest.raises(ValueError):
        reconcile(data, cross)


def test_archive_excludes_membership_and_nodes():
    def fields(obj):
        if isinstance(obj, dict):
            yield from obj.keys()
            for item in obj.values():
                yield from fields(item)
        if isinstance(obj,list):
            for item in obj:
                yield from fields(item)
    blocked = {"student","stid","crsid","id_map","assignment","membership","edge_list","baskets",
               "class_ids","students","individuals","student_ids","course_ids","name","flags","contacts"}
    for file in (ARCHIVE, PAIRS):
        assert not set(fields(read(file))) & blocked
