from collections import Counter

import pytest

from . import berkeley_econ as ec, berkeley_econ_source as src


def test_pages_no_identity_or_enrollment_fields():
    rows = ec._load()["offerings"]
    assert len(rows)==len({r["ccn"] for r in rows})==344
    assert Counter(r["page"] for r in rows)=={1:100,2:100,3:100,4:44}
    assert all(set(r)=={"page","row","ccn","course","section","component","level","room","days",
                        "start","end","units"} for r in rows)
    for f in (src.FILE,ec.INDEX):
        raw = f.read_text("utf8")
        assert not any(x in raw.lower() for x in ("instructor", "staff", "teacher", "enrolled", "@"))
    with pytest.raises(ValueError):
        src.verify(rows+[rows[-1]],ec._load()["pages"])


def test_scope_ledger_and_nonadditive_limits():
    data = ec.summary()
    assert data["distinct_course_codes"] == 61 and data["undergraduate_course_codes"] == 29
    assert data["undergraduate_ccns"] == 206
    assert data["undergraduate_components"] == dict(DIS=173,LEC=27,IND=1,GRP=5)
    assert data["state"] == dict(physical_time=239,online_time=1,unscheduled_or_unknown=102,time_only=2)
    assert (data["rooms"],data["nominal_rooms"],data["ccns_with_nominal_room"]) == (100,91,204)
    assert data["ug_ccns_with_nominal_room"]==194
    assert data["indexed_ug_components"] == dict(LEC=8,DIS=30) and data["indexed_ccns"] == 41
    assert data["historical_limit_above_room"] == ["21900"] and data["simultaneous_room_pairs"]==0
    rows = {r["ccn"]:r for r in ec.sections()}
    assert rows["21900"]["nominal_ceiling"]==222 and rows["21900"]["historical_limit"]==225
    assert rows["21902"]["state"]=="online_time" and rows["21902"]["physical_room"] is None
    assert rows["21937"]["nominal_ceiling"]==41 and rows["21937"]["regular_dates"] is None
    assert rows["21852"]["phase_one"]=="exempt_from_upper_division_major_filter"
    assert rows["21958"]["indexed"]["other_display_codes"]==["ENVECON C181"]
    assert all(r["section_max"] is r["availability"] is r["registration_package"] is None
               for r in rows.values())


def test_display_pairs_do_not_induce_registration_rights():
    rows = list(ec.options())
    pairs = [r for r in rows if r["discussion_ccn"]]
    assert len(pairs)==173 and len({r["course"]for r in pairs})==21
    assert len(rows)-len(pairs)==6 and not any(r["weekly_overlap"] for r in pairs)
    assert all(r["units_once"]==4 for r in pairs)
    assert sum(r["historical_pair_bound"] is not None for r in pairs)==8
    assert all(r["actual_capacity"] is r["official_link"] is None for r in rows)


def test_dept_html_projection_no_person_fields():
    pytest.importorskip("bs4")
    html = "<table><thead><tr>"+"".join(f"<th>{t}</th>" for t in src.COLUMNS)+"""</tr></thead>
    <tbody><tr><td><a href="https://econ.berkeley.edu/course/2026-fall-econ-109-001-lec-001">omit</a></td>
    <td>109</td><td>10002</td><td>Undergraduate</td><td>Dwinelle 145</td><td>2026 Fall</td>
    <td>Tu 5:00pm - 7:59pm</td><td>4</td><td>Lecture</td><td>omit</td></tr></tbody></table>"""
    (row,_), = src.table_rows(html,1)
    assert (row["days"],row["start"],row["end"])==("T","17:00","19:59")
    assert src.detail(row) in html and "omit" not in str(row)
    for old,new in (("2026 Fall","2027 Spring"),("lec-001","lec-002"),("7:59pm","7:59"),("CCN","Other")):
        with pytest.raises(ValueError):
            list(src.table_rows(html.replace(old,new),1))
