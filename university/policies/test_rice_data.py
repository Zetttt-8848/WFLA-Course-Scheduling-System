from collections import Counter

import pytest

from .rice import _listing
from .rice_data import _encode, meetings, metadata, sections, slot_time, summarize


def test_term_coverage_and_partial_slots():
    meta = metadata()
    report = summarize()
    assert report["menu_subjects"] == report["subjects_with_results"] == 95
    assert set(meta["sources"]) - set(meta["term_menu"]["codes"]) == {"AMCI", "HEBR"}
    assert meta["term_menu"]["term"] == "202710"
    assert report["section_keys"] == 4917 and report["meeting_rows"] == 5319
    assert report["timed_rows"] == 2512 and report["complete_timed_sections"] == 2110
    assert report["official_total_ug_sections"] is report["availability_verified"] is None
    rows = list(meetings())
    assert all(r["first"] is r["last"] is r["room_id"] is r["section_max"] is None for r in rows)
    assert any(r["days"] == "TR" and r["start"] is None and r["clock_status"] == "unknown"
               for r in rows)
    assert Counter(r["ref"] for r in rows) == {
        r["ref"]: max(1, len(r["slots"])) for r in sections()
    }


def test_rice_multiple_slots_are_atomic():
    rows = [r for r in meetings() if r["ref"] == "13100"]
    assert [(r["course"], r["days"], r["start"], r["end"]) for r in rows] == [
        ("CMOR 220", "MW", "13:00", "13:50"), ("CMOR 220", "W", "18:00", "18:50")
    ]
    assert slot_time(None) == (None, None, None)
    with pytest.raises(ValueError):
        slot_time("9-DEC-2026 2:00PM - 5:00PM W")


def test_extract_is_whitelisted_and_excludes_exams():
    bs = pytest.importorskip("bs4")
    html = """
    <table><tr>
      <td class="cls-crn">10001</td><td class="cls-crs">ABC 100 001</td>
      <td class="cls-ses">Full Term</td><td class="cls-ins">PRIVATE</td>
      <td class="cls-mtg">
        <div data-mtg-type="CLAS"><div>1:00PM - 1:50PM MW</div></div>
        <div data-mtg-type="FINL"><div>9-DEC-2026 2:00PM - 5:00PM W</div></div>
      </td><td class="cls-crd">1 OR 3</td>
    </tr></table>"""
    r, = list(_listing(bs.BeautifulSoup(html, "html.parser")))
    assert "PRIVATE" not in str(r) and "DEC" not in str(r)
    assert _encode("ABC", r) == ["ABC", "10001", "ABC 100", "001", "Full Term",
                                 "1 OR 3", [("MW", "13:00", "13:50")]]
