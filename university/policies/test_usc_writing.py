from collections import Counter
from . import usc_dialogs as d


def test_writing_panel_dates():
    rows = list(d.meetings("writing"))
    assert len(rows) == len({r["section"] for r in rows}) == 287
    assert Counter((r["course"],r["session"]) for r in rows) == {
        ("WRIT 150","001"):154, ("WRIT 150","592"):8, ("WRIT 340","001"):123, ("WRIT 340","902"):2}
    assert Counter(r["reference_status"] for r in rows) == {"match":277,"missing_in_pdf":10}
    assert all(r["fixed"] and r["link_logic"] is None and r["room"] is None and
               r["eligibility_verified"] is None for r in rows)
    assert all(bool(r["calendar_dates"]) == (r["session"] == "001") for r in rows)
    unusual = {r["section"]: r for r in rows if r["session"] != "001"}
    assert set(unusual) == set("64976 64977 64983 64987 64989 64993 64994 64999 66822 66832".split())
    assert {r["first"] for r in unusual.values() if r["session"] == "592"} == {"2026-08-24"}
    assert {r["first"] for r in unusual.values() if r["session"] == "902"} == {"2026-08-02"}
    assert all(r["calendar"]["finals_first"] == r["calendar"]["finals_last"] == "2026-12-04"
               for r in unusual.values() if r["session"] == "902")
    assert sum(r["section_max"] for r in rows if r["session"] == "592") == 118
    assert sum(r["section_max"] for r in rows if r["session"] == "902") == 25
    assert next(d.progress_rows("writing"))["coverage"]["syllabus_panels"] == {"fetch_error":287}


def test_target_cohorts_are_distinct():
    # Explicit source links are preserved under the selected listing only.
    newest = {k: d._target(k) for k in ("pressure","biomedical","extras")}
    assert [len(v) for v in newest.values()] == [29,35,32]
    ids = [sid for batch in newest.values() for sid in batch]
    assert len(ids) == len(set(ids))
    assert {sid for s in newest.values() for sid,r in s.items() if r["listings_for_id"] == 2} == {
        i for _, distinct in d.ALIASES.values() for i in distinct}
    assert sum(len(v) for v in d.BATCHES.values()) == len(set().union(*d.BATCHES.values()))
