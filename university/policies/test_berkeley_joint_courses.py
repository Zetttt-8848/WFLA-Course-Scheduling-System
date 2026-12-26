from collections import Counter

import pytest

from . import berkeley_joint_courses as p


def test_primary_association_and_dates():
    data = p.extra.load(p.FILE,p.DIGEST)
    indexed,parents = p.extra.index(data)
    rows = list(p.meetings())
    assert len(indexed)==len(rows)==24 and len(parents)==15
    assert len(list(p.enhanced()))==1271
    assert Counter(r["component"] for r in rows)=={"LEC":9,"DIS":15}
    assert {(r["first"],r["last"]) for r in rows}=={("2026-08-26","2026-12-11")}
    for r in rows:
        assert r["parent_ccn"]==parents.get(r["ccn"])
        assert r["candidate_dates"] and "2026-11-26" not in r["candidate_dates"]
        assert r["registration_source"]==r["class_url"]==r["date_source"]
        assert r["actual_enrollment"] is r["official_availability"] is None
    indexed["23018"]["linked"][0]["limit"] += 1
    with pytest.raises(ValueError,match="limit"):
        p.extra.index(data)


def test_units_and_catalog():
    rows = list(p.options())
    assert len(rows)==18 and sum(x["units"]==4 for x in rows)==9
    assert not any(x["weekly_overlap"] for x in rows)
    assert all(sum(v["weekly_hours"].values())==v["units"]*3 for v in p.rules().values())
    assert p.rules()["ENGIN 40"]["recommended"]==("CHEM 1B",)
    assert p.rules()["MATSCI 131"]["assessment"]=="no_final"
    assert p.rules()["PHYSICS 141A"]["prior_or_concurrent_any"]==("PHYSICS 137B",)
    assert all(x["automatic_clearance"] is None for x in p.rules().values())
    with pytest.raises(ValueError,match="Conflicting fixed units"):
        list(p.project([dict(course="X",fixed_units=u,ccn="A") for u in (1,2)]))


def test_final_rooms_and_non_authoritative_capacity():
    rows = {r["ccn"]:r for r in p.meetings()}
    assert rows["29457"]["nominal_ceiling"]==108
    assert rows["30179"]["historical_example_seats"]==86 and rows["30179"]["nominal_ceiling"] is None
    assert sum(r["nominal_ceiling"] is None for r in rows.values())==6
    assert rows["24559"]["section_limit"]-rows["24559"]["nominal_ceiling"]==37
    exams = {r["ccn"]:r for r in p.finals()}
    assert set(exams)==set(p.ROOMS) and len(exams)==8
    assert exams["23018"]["rooms"]==["Morgan 101","Mulford 159"]
    assert exams["23018"]["room"] is exams["23018"]["room_split"] is None
    assert all(e["duration_minutes"]==180 and e["exam_seating_capacity"] is None for e in exams.values())


def test_literal_projection_and_partial_bundle():
    summary = p.summary()
    assert (summary["sample_tables"],summary["alternatives"])==(46,70)
    assert (summary["observed_named_codes"],summary["named_codes"])==(30,32)
    assert summary["missing_codes"]==["ENGIN 7","PHYSICS 12"]
    assert summary["complete_by_literal_code"]==[(40,1,15),(40,2,16),(44,1,16),(44,2,17),(45,1,15),(45,3,15)]
    assert all(not x["fully_named_selection"] or not x["unresolved_slots"] for x in p.plans())
    choices = list(p.table45_core())
    assert len(choices)==3 and all(x["units"]==11 for x in choices)
    clash, = [r for x in choices for r in x["conflicts"]]
    assert clash==dict(keys=("29298","23998"),first="2026-08-27",last="2026-12-03",days=14,
                       start="13:00",end="14:00")
    assert {x["keys"][-1] for x in choices if not x["conflicts"]}=={"22996","22997"}
