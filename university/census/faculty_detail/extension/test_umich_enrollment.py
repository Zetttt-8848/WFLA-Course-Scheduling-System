from copy import deepcopy

import pytest

from . import umich_enrollment as ue


def test_study_fields_within_level_and_group():
    d = ue.read(ue.FILE)
    rows = list(ue.progress_rows())
    assert [x["coverage"]["four_levels_sum"] for x in rows] == [34177, 35078, 36606]
    assert sum(x["coverage"]["reported_cells"] for x in rows) == 1158
    assert all(x["status"] == "reference_only" and "N" not in x for x in rows)
    a = d["facts"]["FA 2026"]
    assert [a["levels"][label]["All"] for label in ue.LEVELS] == [5839, 8789, 9200, 12778]
    assert a["levels"]["NCFD"]["All"] == 339 and a["summary"]["All"] == 54181
    assert a["SENIOR"]["Engineering"]["COMPUTER SCIENCE"] == 567
    assert a["SENIOR"]["Literature, Sci, and the Arts"]["COMPUTER SCIENCE"] == 407
    assert "COMPUTER SCIENCE" not in a["FRESHMAN"]["Engineering"]
    assert a["SENIOR"]["Engineering"]["ENGINEERING: FIRST YEAR"] == 18


def test_discarded_or_ignored_filter_fails():
    a = ue.read(ue.FILE)["facts"]["FA 2026"]
    changed = deepcopy(a)
    changed["SOPHOMORE"] = a["FRESHMAN"]
    with pytest.raises(ValueError, match="Filter"):
        ue.reconcile(changed)
    changed = deepcopy(a)
    changed["SENIOR"]["Engineering"]["COMPUTER SCIENCE"] += 1
    changed["SENIOR"]["Literature, Sci, and the Arts"]["COMPUTER SCIENCE"] -= 1
    with pytest.raises(ValueError, match="Study fields"):
        ue.reconcile(changed)
    a["summary"]["Engineering"] -= 1
    with pytest.raises(ValueError, match="summary"):
        ue.reconcile(a)


def test_synthetic_grid_rejects_duplicate_or_partial_subtotals():
    header = ",".join(ue.HEADERS["fields"]) + "\n"
    line = "FA 2026,SECOND FIELD,Test college,8\n"
    assert ue.parse((header + line).encode(), "SENIOR")["FA 2026"]["Test college"]["SECOND FIELD"] == 8
    for body in (line * 2, line.replace("Test college", "All"), line.replace(",8", ",-")):
        with pytest.raises(ValueError):
            ue.parse((header + body).encode(), "SENIOR")
