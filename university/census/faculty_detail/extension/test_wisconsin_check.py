from . import wisconsin_check as w


def test_denominators_and_uncertainty():
    rows = list(w.pending_rows())
    assert w.summary(rows) == {
        "affected_figs": 14, "registration_numbers": 15, "missing_count": 18, "timed_same_key": 0,
        "statuses": {"meridian_missing": {"slots": 13, "distinct_keys": 12},
                     "online_time_unknown": {"slots": 5, "distinct_keys": 2}},
    }
    assert all(r["second_timetable"] is r["confirmed_start"] is r["confirmed_end"] is None for r in rows)
    assert all((r["days"] is None) == (r["status"] == "online_time_unknown") for r in rows)
    assert [(r["component"], r["section"], r["days"]) for r in rows if r["registration_number"] == "27210"] == [
        ("LEC", "1", "T"), ("DIS", "306", "W")]


def test_second_appearance_would_not_silently_fill_missing_time():
    groups = list(w.figs.templates())
    slot = next(s for group in groups for s in group["slots"] if s["class_number"] == "27207")
    slot["alternatives"][0]["components"][0]["status"] = "timed"
    match, = [r for r in w.gaps(groups) if r["timed_same_key_in_fig"]]
    assert match["registration_number"] == "27210" and match["confirmed_start"] is None
