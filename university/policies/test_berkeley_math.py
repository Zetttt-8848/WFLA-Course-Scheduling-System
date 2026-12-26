import json
from pathlib import Path

import pytest

from . import berkeley, berkeley_math as bm


def test_department_snapshot_is_anonymous_and_ccn_keyed():
    rows = list(bm.sections())
    assert len(rows) == len({r["ccn"] for r in rows}) == 76
    assert {r["ccn"] for r in rows}.isdisjoint(r["ccn"] for r in berkeley.sections())
    assert all(r["linked_ccns"] is r["live_limit"] is r["seat_available"] is None for r in rows)
    assert next(r["section"] for r in rows if r["ccn"]=="27672") == "10"
    assert {r["course"] for r in rows if r["honors"]} == {"MATH H104","MATH H113","MATH H185"}
    assert {r["course"] for r in rows if r["crosslist_prefix"]} == {"MATH C218A"}
    raw = Path(bm.FILE).read_text("utf8")
    assert all(key not in raw.lower() for key in ("@", "instructor", "teacher", "staff", "enrolled"))
    assert all(set(r)=={"ccn","course","section","component","days","start","end","room","link"}
               for r in json.loads(raw)["offerings"])


def test_rooms_and_registration_are_independent():
    rooms = {r["room"]:r for r in bm.rooms()}
    assert rooms["Evans 732"]["nominal_ceiling"] == 27
    assert rooms["Evans 732"]["supplement"]["chair_count"] == 28
    assert {name for name,s in rooms.items() if s["nominal_ceiling"] is None} == {
        "Wheeler 102","Wheeler 204","The Gateway Building B1026"}
    row, = (r for r in bm.sections() if r["ccn"]=="22384")
    assert row["historical_limit"] == 640 and row["nominal_ceiling"] == 744
    assert row["needs_matching_discussion"] and row["linked_ccns"] is None
    assert row["last"] == "2026-12-11" and row["regular_dates"][-1] == "2026-12-04"
    assert "2026-11-25" not in row["regular_dates"]
    assert next(r for r in bm.sections() if r["ccn"]=="27288")["regular_dates"] is None


def test_summary_and_joint_room_check():
    data = next(bm.progress_rows())["coverage"]
    assert data["by_band"]=={"lower":18,"upper":39,"graduate":19}
    assert data["components"]=={"LEC":67,"GRP":6,"SEM":2,"LAB":1}
    assert (data["matched_indexed_limits"], data["historical_lecture_limits_sum"]) == (12,4112)
    assert (data["rooms"],data["rooms_with_nominal_ceiling"],data["ccns_with_nominal_ceiling"]) == (38,35,73)
    assert data["historical_dated_projection"] == 456 and data["need_discussion"] == 15
    assert data["simultaneous_room_pairs"] == 0


def test_minimal_html_and_no_extra_fields():
    pytest.importorskip("bs4")
    row = """<tr><td><a href="https://classes.berkeley.edu/content/2026-fall-math-51-001-lec-001">
              51 001 LEC</a></td><td>REDACT</td><td>TuTh 09:30AM - 10:59AM</td>
              <td>Wheeler 150</td><td>REDACT</td><td>27288</td></tr>"""
    def table(contents):
        return """<title>Fall 2026</title><table><thead><tr><th>Course</th><th>Course Title</th>
        <th>Days/Time</th><th>Location</th><th>Instructor</th><th>Course Control Number</th>
        </tr></thead><tbody>"""+contents+"</tbody></table>"
    result, = bm.extract(table(row))
    assert result["days"] == "TR" and result["end"]=="10:59" and "REDACT" not in str(result)
    for bad in (table(row+row),table(row).replace("Fall 2026","Spring 2027"),
                table(row).replace("10:59AM","10:59"),table(row).replace("51-001","52-001")):
        with pytest.raises(ValueError):
            bm.extract(bad)
