from collections import Counter

from . import usc_dialogs, usc_focus, usc_partitions as p, usc_witnesses as w


def test_complete_independent_dates_and_scope():
    rows = [r for b in p.BATCHES for r in usc_dialogs.meetings(b)]
    assert len(rows) == len({r["section"] for r in rows}) == 67
    assert Counter(r["session"] for r in rows) == {"001":64,"014":3}
    assert all(r["fixed"] and r["reference_status"] == "match" and len(r["reference_fields"]) == 9
               and r["dates_retrieved"].startswith("2026-12-26") for r in rows)
    assert all((r["session"] == "001") == bool(r["calendar_dates"]) for r in rows)
    assert {r["section"] for r in rows if r["quiz_use"] == "unverified"} == {"31111","31337","31336"}
    assert all(r["attendance_dates"] is r["actual_focus_minutes"] is r["room"] is None for r in rows)
    assert all(r["seat_available"] is r["link_logic"] is None for r in rows)
    assert Counter(r["course"] for r in rows if r["listings_for_id"] == 2) == {"EE 451":2, "EE 457":8}
    courses = {r["course"] for r in rows}
    assert {(e["course"], e["date"], e["start"]) for e in usc_focus.exam_events() if e["course"] in courses} == {
        ("PHYS 152","2026-12-11","08:00"),("EE 457","2026-12-12","16:30"),("BISC 320","2026-12-14","16:30")}


def test_den_not_pooled_into_upc():
    rows = [r for r in p.observations("extras") if r["review_den"]]
    assert {r["section"] for r in rows} == {"31305","31285","31336"}
    assert all(r["scope"] == "Viterbi DEN" and r["session_page"] == 1 and not r["campus_reference"]
               and r["confirmed_location"] is r["den_permission"] is None for r in rows)
    groups = {r["session"]:r for r in p.groups("extras") if r["course"] == "EE 457"}
    assert groups["001"]["public_denominators"] == {"Lecture":145, "Discussion":187, "Quiz":200}
    assert groups["014"]["public_denominators"] == {"Lecture":20, "Discussion":20, "Quiz":20}
    assert Counter(c["session"] for c in p.within_session("extras","EE 457")) == {"001":4,"014":1}
    assert Counter(c["status"] for c in w.inspect(["EE 457"],batches=("extras",))) == {
        "no_listed_overlap":4, "unresolved":14}


def test_all_component_variants_and_capacity_ceiling():
    groups = {r["course"]:r["label_ceiling"] for r in p.groups("biomedical")}
    assert groups == {"BISC 320":240,"BME 413":65,"BME 445A":64,"HBIO 301":112,"EE 348":45,"EE 354":40}
    assert Counter(c["status"] for c in w.inspect(["PHYS 152"],batches=("extras",))) == {
        "regular_overlap":7, "no_listed_overlap":35}
    for names,expected in [(["BME 413","EE 348"],2), (["BME 445A","HBIO 301"],21),
                           (["BISC 320","EE 354","BME 413"],144),(["BISC 320","EE 354","EE 348"],72)]:
        assert Counter(c["status"] for c in w.inspect(names,batches=("biomedical",))) == {"regular_overlap":expected}
