from collections import Counter
import pytest
from . import usc_dialogs, usc_focus, usc_witnesses as w


def test_pressure_full_scope_dates_and_capacity():
    rows = list(usc_dialogs.meetings("pressure"))
    assert len(rows) == len({r["section"] for r in rows}) == 29
    assert all(r["session"] == "001" and len(r["reference_fields"]) == 9 and
               r["reference_status"] == "match" and r["fixed"] and r["calendar_dates"] for r in rows)
    assert Counter(r["dates_retrieved"][:10] for r in rows) == {"2026-12-20":26, "2026-12-26":3}
    assert all(r["seat_available"] is r["room"] is r["attendance_dates"] is None for r in rows)
    caps = {(r["course"], r["component"]): r["section_max_sum"] for r in w.components()}
    assert caps == {("ISE 315","Lecture/Lab"):65, ("ISE 370","Lecture"):55, ("ISE 370","Lab"):55,
                    ("ISE 382","Lecture"):40, ("ISE 382","Discussion"):40, ("MATH 226","Lecture"):298,
                    ("MATH 226","Discussion"):298, ("MATH 229","Lecture"):98, ("MATH 229","Discussion"):98}
    assert [r["ids"] for r in w.components() if r["aliases"] == ["TAC 383"]] == [["31628"], ["31629"]]
    assert next(w.progress_rows())["coverage"]["observed_on"] == ["2026-12-20", "2026-12-26"]
    exams = [r for r in usc_focus.exam_events() if r["course"] in ("MATH 226", "MATH 229")]
    assert len(exams) == 2 and {(r["date"],r["start"],r["end"]) for r in exams} == {
        ("2026-12-09","14:00","16:00")}


def test_exhaustive_order_free_date_witnesses():
    for maths, count in [("MATH 226",72), ("MATH 229",8)]:
        choices = list(w.inspect(["ISE 315", "ISE 382", maths]))
        assert len(choices) == count
        assert all(r["status"] == "regular_overlap" and not r["unresolved"] for r in choices)
        assert all(r["confirmed_pairing"] is r["seats_available"] is None for r in choices)
        assert all(any(not hit["includes_quiz"] and hit["count_days"] > 0 and hit["courses"][1] == maths
                       for hit in selection["overlaps"]) for selection in choices)
        # Each course omission removes the all-pairs obstruction.
        for a, b in [("ISE 315", maths), ("ISE 382", maths), ("ISE 315", "ISE 382")]:
            assert any(r["status"] == "no_listed_overlap" for r in w.inspect([a,b]))
    hit = next(w.inspect(["ISE 315","ISE 382","MATH 229"]))["overlaps"][0]
    assert hit["sections"] == ["31629","39580"]
    assert (hit["first_day"],hit["start"],hit["end"]) == ("2026-08-28","09:30","09:50")


def test_reject_unknown_duplicates_and_alias():
    for labels in ([], ["ISE 315","ISE 315"], ["TAC 383"], ["MATH 22"]):
        with pytest.raises(ValueError):
            list(w.inspect(labels))
    with pytest.raises(ValueError):
        list(w.inspect(["ISE 315"], batches=("pressure", "pressure")))
    assert all(x["status"] == "unresolved" for x in w.inspect(["CSCI 270"], batches=("cs",)))
