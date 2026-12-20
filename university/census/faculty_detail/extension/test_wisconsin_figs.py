import json
import pytest

from . import wisconsin_figs as w


def test_group_and_class_occurrences_are_not_seats():
    d = w.read(w.FILE)
    summary, = w.validate(d)
    assert summary["packages"] == 66 and summary["mandatory_slots"] == 183
    assert summary["full_required_clock_sets"] == 52 and summary["known_clashes"] == 0
    assert len(list(w.progress_rows())) == 1
    assert d["controls"]["unique_required_class_numbers"] == 176
    assert d["controls"]["distinct_required_subject_pairs"] == 164
    assert d["controls"]["required_numbers_in_multiple_groups"]["13157"] == ["9", "66"]
    assert len(d["controls"]["shared_timed_components"]) == 27
    templates = {g["fig"]: g for g in w.templates()}
    pairs = list(w.pair_rows())
    assert len(pairs) == 168 and sum(p["fig"] == "52" for p in pairs) == 1
    assert all(g["headcount"] is None and g["seat_limit"] is None for g in templates.values())
    assert all(p["headcount"] is None for p in pairs)
    assert "@" not in json.dumps(d)
    assert templates["56"]["credits"] == [9, 10] and not templates["56"]["slots"][3]["required"]
    slot = templates["52"]["slots"][2]
    assert slot["class_number"] is None and len(slot["alternatives"]) == 4 and not slot["required"]
    assert templates["63"]["slots"][0]["alternatives"][0]["components"][0]["status"] == "online_time_unknown"
    assert not templates["63"]["complete_required_clock"]
    assert templates["40"]["complete_required_clock"]


def test_do_not_infer_meridian_or_assume_no_time():
    parts = w.split_meetings("LEC 2: 7:45 am–9:00 T + DIS 301: 12:05 pm–12:55 pm R")[0]["components"]
    assert parts[0]["status"] == "meridian_missing" and "end" not in parts[0]
    assert parts[1]["start"] == 725 and parts[1]["end"] == 775
    base = (1, 1, parts[1])
    assert w.overlap([base, (2, 2, dict(parts[1], days="WR"))]) == [[1, 1, 2, 2, "R"]]
    assert not w.overlap([base, (2, 2, dict(parts[1], start=775, end=800))])
    with pytest.raises(ValueError):
        w.split_meetings("LEC 1: 12:00 pm–11:00 am T")


def test_separate_identifiers_and_repeated_events_checked():
    f = w.read(w.FILE)["facts"]
    f["detail"]["66"]["slots"][1]["meetings"] = "LEC 3: 12:05 pm–12:54 pm MWF"
    with pytest.raises(ValueError, match="Class number"):
        w.reconcile(f)
    f = w.read(w.FILE)["facts"]
    f["detail"]["56"]["slots"][3]["required"] = True
    with pytest.raises(ValueError):
        w.reconcile(f)
    f = w.read(w.FILE)["facts"]
    f["catalog"]["7"]["subjects"][0] = "Other Department"
    with pytest.raises(ValueError, match="Subject"):
        w.reconcile(f)
