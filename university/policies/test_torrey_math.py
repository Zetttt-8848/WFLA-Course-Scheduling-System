from datetime import datetime
import os

import pytest

from . import torrey_math as h,torrey_math_source as source


def test_parse_without_names_or_free_form_content():
    raw = "012B ignored E 00000001 002-003-DI DI Th 12:15PM-1:05PM APM B402A IGNORED"
    r = source.component(raw,2)
    assert r["id"]=="00000001" and r["days"]=="R"
    assert (r["start"],r["end"])==("12:15","13:05")
    assert (r["building"],r["room"])==("APM","B402A")
    assert "IGNORED" not in str(r)
    assert source.component("EL00000001 001-001-LA LA TBD",4)["missing"]=="TBD"
    assert source.component("001-005-DI DI T 05:00 PM-05:50 PM WLH 1000",1)["id"]==""
    assert source.component("MI F 09:00 AM-10:20 AM TBD 10/23/2026",1) is None
    with pytest.raises(ValueError):
        source.clock("15:00","PM")
    with pytest.raises(ValueError):
        source.project([["E 00000001 001-001-LA LA TBD"]])
    with pytest.raises(ValueError):
        h.validate([dict(r,unapproved="")])
    with pytest.raises(ValueError):
        h.validate([])


def test_snapshot_counts_are_not_occupancy_or_seats():
    a=h.summary()
    assert len(source.ANCHORS)==a["groups"]==80
    assert len(set(source.ANCHORS))==a["courses"]==45
    assert sum(a["per_page"].values())==sum(a["statuses"].values())==a["components"]==422
    assert a["statuses"]==dict(listed=380,canceled=15,added=27)
    assert a["by_component"]==dict(LE=76,DI=340,SE=3,LA=2,IT=1)
    assert a["ids"]==420 and a["clocks"]==419
    assert a["screened"]==401 and a["screened_capacity_matches"]==299
    assert a["dated_mi"]==52 and a["active_mi_observations"]==50
    assert a["reported_course_limits"] is a["actual_package_links"] is None
    assert a["overlapping_physical_pairs"]==1


def test_room_overlap_requires_a_physical_room_and_a_common_date():
    a=dict(id="00000001",room_kind="physical",review_fields=[],building="X",room="1",
           start="09:30",end="10:20",projected_dates=["2026-10-14"])
    b=dict(a,id="00000002")
    assert list(h._coincident([a,b]))[0]["shared_meeting"] is None
    for alt in [dict(b,room_kind="remote"),dict(b,review_fields=["held"]),
                dict(b,projected_dates=["2026-10-21"]),dict(b,start="10:20",end="11:10")]:
        assert not list(h._coincident([a,alt]))


def _twelve(clock):
    return datetime.strptime(clock,"%H:%M").strftime("%I:%M %p")


def _sample_lines(rows):
    """Synthetic typography from the local projection. Not the original PDF."""
    pages=[[] for _ in range(13)]
    for r in sorted(rows,key=lambda x:(x["page"],x["course"],x["section"])):
        if r["missing"]:
            details = r["missing"]
        else:
            clock = _twelve(r["start"])+"-"+_twelve(r["end"])
            place = r["building"]+" "+r["room"] if r["building"] else "TBA"
            details = r["days"].replace("R","Th")+" "+clock+" "+place
        page=pages[r["page"]-1]
        page.append("E "+(r["id"] or "")+" "+r["section"]+" "+r["component"]+" "+details)
        for e in h._special(r):
            d=datetime.fromisoformat(e["date"])
            page.append("MI "+["M","T","W","Th","F"][d.weekday()]+" "+_twelve(e["start"])
                        +"-"+_twelve(e["end"])+" TBD "+d.strftime("%m/%d/%Y"))
    return pages


def test_local_snapshot_and_synthetic_visual_roundtrip():
    path=os.environ.get("WFLA_UCSD_MATH_CSV")
    if path:
        assert h.audit(path)==h.summary()
        rows=list(h.sections(path))
        assert len(list(h.sections(path,screened=True)))==401
        assert len(list(h.dated_meetings(path)))==50
        assert len(list(h.options(path)))==333
        assert all(r["verified_link"] is None for r in rows)
        pair,=h.coincident(path)
        assert pair["ids"]==("00001773","00001774") and len(pair["projected_common_dates"])==10
        assert h._digest(source.project(_sample_lines(rows)))==h.summary()["projection_sha256"]
        data=h.read_projection(path)
        data[0]["room"]="001"
        with pytest.raises(ValueError):
            h.verify(data)
    original=os.environ.get("WFLA_UCSD_MATH_PDF")
    if original:
        assert h._audit(source.extract(original))==h.summary()
