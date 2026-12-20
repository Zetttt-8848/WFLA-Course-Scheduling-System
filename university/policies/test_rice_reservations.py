import json

import pytest

from .rice_cases import summarize
from .rice_reservations import COHORT, DATA, _parse, meetings


def test_matriculant_reservations_are_local_to_each_class():
    rows = {r["ref"]: r for r in meetings()}
    target = ["12422", "12423", "12424", "12425"]
    assert [rows[ref]["reserved"] for ref in target] == [60, 59, 60, 60]
    assert {r for r in rows if rows[r]["cohort"] == COHORT} == set(target)
    assert all(rows[r]["section_max"] == 72 and rows[r]["course"] == "COMP 140" for r in target)
    assert all(r["reserved"] is None and r["cohort"] is None for k, r in rows.items() if k not in target)
    assert summarize("COMP")["aggregate"] == {"calls": 81, "numerator": 2041, "denominator": 4646}
    for r in json.loads(DATA.read_text("utf8"))["records"].values():
        assert set(r) == {"code", "section_max", "reserved", "cohort", "as_of", "source"}


def test_invalid_earmark_is_refused():
    bs = pytest.importorskip("bs4")
    html = """
    <h2>EX 001 010 (CRN: 10020)</h2>
    <div><b>Section Max Enrollment:</b> 30</div>
    <div><b>Section Enrolled:</b> 13 (Reserved + All Others)</div>
    <div><b>Reserved Seats for Fall Semester 2026 Matriculants:</b> 35 (18 Available)</div>
    <div><b>Enrollment data as of:</b> 20-DEC-2026 3:30AM</div>"""
    with pytest.raises(ValueError):
        _parse(bs.BeautifulSoup(html, "html.parser"), "EX 001 010", "10020")
