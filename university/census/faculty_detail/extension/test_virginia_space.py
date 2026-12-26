from collections import Counter

import pytest

from . import virginia_space as v


def test_positive_cells_and_independent_historical_margins():
    rows = list(v.room_bins())
    assert len(rows) == 172
    cols, ratios = Counter(), Counter()
    for r in rows:
        cols[r["class_enrollment_range"]] += r["scheduled_classes"]
        ratios[r["ratio_bound"]] += r["scheduled_classes"]
    census = list(v.teaching_inventory())
    assert len(census) == 26
    assert cols == {r["range"]: r["classes_by_enrollment"] for r in census}
    assert sum(r["rooms_by_capacity"] for r in census) == 191
    assert sum(cols.values()) == 2867
    assert ratios == {"above_100": 24, "below_80": 1071, "80_to_100": 38, "indeterminate": 1734}
    assert next(v.progress_rows())["status"] == "reference_only"


def test_bounds_hold_at_all_bin_endpoints():
    for r in v.room_bins():
        c, e = r["room_capacity_range"], r["class_enrollment_range"]
        endpoints = [s / room for s in e for room in c]
        result = r["ratio_bound"]
        if result == "above_100":
            assert min(endpoints) > 1
        elif result == "below_80":
            assert max(endpoints) < 0.8
        elif result == "80_to_100":
            assert 0.8 <= min(endpoints) <= max(endpoints) <= 1
        else:
            assert (min(endpoints) < 0.8 <= max(endpoints)) or (min(endpoints) <= 1 < max(endpoints))
    assert v.interval(250) == (201, 250)
    assert v.interval(200) == (191, 200)
    assert v.ratio_class(10, 10) == "indeterminate"


def test_different_units_and_unresolved_differences_remain_visible():
    d = v.read(v.FILE)
    assert d["facts"]["p18"]["division_all_degrees_2021"]["Arts"] is None
    assert d["facts"]["p18"]["first_years_engagements"][-2:] == [None, None]
    assert d["facts"]["p18"]["projected_first_years_engagements"][-2:] == [1900, 2800]
    assert d["controls"]["position_parts_minus_shown_total"]["Social Sciences"] == 1
    assert d["controls"]["bachelor_chart_minus_2021_22_undergrad_series"] == 1588
    assert d["controls"]["division_staff_plus_faculty_labels_sum"] == 1407


def test_transcription_and_column_tampering():
    d = v.read(v.FILE)
    d["facts"]["p22"]["positive_cells"][1][2] -= 1
    with pytest.raises(ValueError, match="columns disagree"):
        v.controls(d["facts"])
    with pytest.raises(ValueError, match="transcription"):
        v.validate(d)
    d = v.read(v.FILE)
    d["sources"]["playbook"]["observed_sha256"] = "a"*64
    with pytest.raises(ValueError, match="identity"):
        v.validate(d)
