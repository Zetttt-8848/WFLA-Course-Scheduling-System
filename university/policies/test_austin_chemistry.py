from datetime import date
import os

import pytest

from . import austin, austin_chemistry as lab, austin_hb


def example():
    return dict(unique="demo", course="CH 104M", days="F", start="11:00", end="13:00",
                first_site="WEL 2.110", dry_site="WEL 2.110", wet_site="WEL 5.146", indexed=True)


def test_windows_and_clock_uncertainty():
    result = list(lab.candidates(example(), assume_group="A"))
    assert len(result) == 15
    assert [w["date"] for w in result if w["activity"] == "dry"] == [
        "2026-09-04", "2026-09-18", "2026-10-02", "2026-10-23", "2026-11-06"]
    assert all(date.fromisoformat(w["date"]).weekday() == 4 for w in result)
    assert [w["week"] for w in result if w["activity"] == "wet"] == [3, 5, 7, 10, 12]
    assert all(w["start"] is None and w["site"] is None for w in result
               if not w["lab_required"] and w["activity"] != "intro")
    assert sum(w["duration_minutes"] for w in result if w["lab_required"]) == 1200
    assert result[-1]["duration_minutes"] == 45
    assert result[-3]["activity"] == "no_lab" and result[-2]["activity"] == "no_class"
    with pytest.raises(ValueError):
        list(lab.windows("B"))


def test_screen_never_clears_enrollment():
    ask = dict(profile=example(), day="2026-10-30", activity="wet", site="WEL 5.146",
               role="graduate_ta", start="11:00", end="13:00")
    assert lab.check_session(**ask)["status"] == "unknown"
    assert lab.check_session(**ask, assume_group="B")["status"] == "unknown"
    ask["assume_group"] = "A"
    decision = lab.check_session(**ask)
    assert decision["status"] == "conditional_match" and decision["enrollment_verified"] is None
    for key, val in (("role", "undergraduate_assistant"), ("start", "11:30"), ("site", "WEL 5.130"),
                     ("day", "2026-11-27"), ("day", "2026-10-29"), ("day", "2026-11-20")):
        assert lab.check_session(**{**ask, key: val})["status"] == "mismatch"
    assert lab.check_session(**{**ask, "role": None})["status"] == "unknown"
    assert lab.check_session(**{**ask, "day": "2026-10-23", "activity": "dry", "site": lab.DRY,
                                "role": "undergraduate_assistant"})["status"] == "conditional_match"
    assert lab.makeup("wet", absence_conflict=True, previous=1, days_after=4)["rejected_by_listed_rules"] == [
        "other_class_or_test", "one_per_kind", "application_window"]
    assert lab.makeup("dry", days_after=3)["eligibility"] is None
    assert next(lab.progress_rows())["evidence_type"] == "real_partial"


def test_two_sides_same_document():
    original, links = os.getenv("WFLA_AUSTIN_PRINT"), os.getenv("WFLA_AUSTIN_HB")
    if not original or not links:
        pytest.skip("Set WFLA_AUSTIN_PRINT and WFLA_AUSTIN_HB")
    rows, docs = austin.sections(original), austin_hb.sections(links)
    profiles = {p["unique"]: p for p in lab.profiles(rows, docs)}
    assert len(profiles) == 150
    assert len([p for p in profiles.values() if p["indexed"]]) == lab.summary()["indexed"]
    assert profiles["53305"]["complementary_number"] == "53185"
    for u, p in profiles.items():
        other = profiles[p["complementary_number"]]
        assert other["first_site"] != p["first_site"]
        assert other["indexed"] == p["indexed"]
        assert other["complementary_number"] == u and p["assigned_group"] is None
        assert p["available"] is None and p["room_capacity"] is None
        assert p["indexed"] == ((p["days"], p["start"]) != ("F", "16:00"))
    with pytest.raises(ValueError):
        list(lab.profiles(rows, [r for r in docs if r["unique"] != "53305"]))
