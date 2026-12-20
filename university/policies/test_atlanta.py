from collections import Counter

import pytest

from .atlanta import alternatives, inventory, meetings, references, summarize
from .atlanta_sources import _math_rows


def test_lecture_studio_link_without_guessing():
    rows = {r["ref"]: r for r in meetings()}
    lec, studio = rows["89438"], rows["89439"]
    assert lec["course"] == studio["course"] == "MATH 1551"
    assert (lec["type"], lec["section"], lec["days"], lec["start"]) == ("lecture", "A", "MW", "08:25")
    assert (studio["type"], studio["section"], studio["days"]) == ("studio", "A01", "F")
    assert (lec["nominal_capacity"], studio["nominal_capacity"]) == (116, 41)
    assert lec["catalog_credits"] == "2"
    options = list(alternatives())
    assert {r["studio"] for r in options if r["lecture"] == "89438"} == {"89439", "89440", "85951"}
    for r in options:
        a, b = rows[r["lecture"]], rows[r["studio"]]
        assert a["type"] == "lecture" and b["type"] == "studio"
        assert a["section"] == b["section"][0]
        assert a["group_id"] == b["group_id"] == r["group_id"]
        assert r["eligibility_verified"] is None
    assert all(r["group_id"] is None for r in rows.values() if r["section"] in ("QH", "QHS", "HP1"))


def test_no_occupancy_inference():
    av = {r["room_id"]: r for r in inventory()}
    archive = {(r["edition"], r["room_id"]): r for r in references()}
    assert len(av) == 443 and len(archive) == 349
    assert all(r["term"] is None and r["service"] is None for r in av.values())
    rows = list(meetings())
    assert len(rows) == len({r["ref"] for r in rows}) == 438
    for r in rows:
        assert r["section_max"] is r["fall_service"] is r["first"] is r["last"] is None
        if r["room_id"]:
            assert r["nominal_capacity"] == av[r["room_id"]]["nominal_capacity"]
        if r["reference_capacity"] is not None:
            for edition in ("2025", "spring27"):
                assert archive[edition, r["room_id"]]["nominal_capacity"] == r["reference_capacity"]
    assert any(r["room"] == "*202" and r["room_id"] is None for r in rows)
    assert all(r["campus"] is None for r in rows if r["room_id"] is None)
    assert Counter(r["clock_status"] for r in rows) == {"fixed": 426, "unknown": 12}
    s = summarize()
    assert s["exact_room_matches"] == 407 and s["with_av_seating"] == 350
    assert s["candidate_pairs"] == 223 and s["both_have_reference"] == 218
    assert s["ug_catalog_keys"] == 400 and s["availability_verified"] is None


def test_header_drift_and_redaction():
    bs = pytest.importorskip("bs4")
    titles = ["CRN", "COURSE", "Section", "Instructor (s)", "Days",
              "Time (start)", "Time (end)", "Building", "Room"]
    cells = ["00001", "1113", "A", "PRIVATE", "TR", "800", "915", "X", "101"]
    html = "<table>" + "".join("<tr>" + "".join(f"<td>{v}</td>" for v in values) +
                               "</tr>" for values in (titles, cells)) + "</table>"
    assert "PRIVATE" not in str(_math_rows(bs.BeautifulSoup(html, "html.parser")))
    with pytest.raises(ValueError):
        _math_rows(bs.BeautifulSoup(html.replace("Instructor (s)", "Other"), "html.parser"))
