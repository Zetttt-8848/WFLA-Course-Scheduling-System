import os
from copy import deepcopy

import pytest

from . import hopkins,hopkins_foundation as h


def test_reserve_labels_are_not_cutoffs_or_actual_counts():
    cards = h.annotations()
    assert len(cards)==36
    assert cards[h.CODE,"09"]["audience"]==h.FIRST
    assert cards[h.CODE,"10"]["audience"]==h.UPPER
    assert cards[h.CODE,"11"]["audience"]==h.FIRST
    assert sum(c["nominal_limit"] for c in cards.values() if c["audience"]==h.UPPER)==108
    assert all(c["subquota"] is c["verified_seats"] is c["individual_eligibility"] is None
               for c in cards.values())
    assert h.summary()["nominal"]=={"seminar":1042,h.FIRST:324,h.UPPER:108}


def test_overlap_uses_half_open_dates_and_no_forced_fall_writing():
    a = [("10:00","11:00",{1})]
    assert not h._overlap(a,[("11:00","11:50",{1})])
    assert not h._overlap(a,[("10:30","11:50",{2})])
    assert h._overlap(a,[("10:30","11:50",{1,2})])
    assert h.summary()["simultaneous_requirement_for_all_first_years"] is None


def test_complete_groups_and_optional_replay():
    snap = h.summary()
    assert snap["optional_fall_pairs"]==87*27 and snap["pairs_with_time_overlap"]==310
    assert snap["section_keys"]==123 and len(snap["query_pages"])==5
    with pytest.raises(ValueError):
        h.audit([])
    folder=os.environ.get("WFLA_JHU_OBSERVATIONS")
    if folder:
        rows=list(hopkins.sections(folder))
        assert h.audit(rows)==snap
        bad=deepcopy(next(r for r in rows if r["course"]==h.CODE))
        bad["section_max"]=20
        with pytest.raises(ValueError):
            list(h.offerings([bad,*rows]))
