import pytest

from . import berkeley_gateway as g


def test_room_catalog_and_projection():
    lines = []
    for code,n in g._COUNTS.items():
        cls,floor = ("Classroom","Lower Level") if code.startswith("B") else ("Lecture Hall","Level 1")
        lines.append(f'"label":"{cls} {code}","type_label":"{cls}s","room_code":"{code}",'
                     f'"floor":"{floor}","capacity":{n},')
    raw = "\n".join(lines).encode()
    assert g.public_projection(raw)==g._COUNTS
    with pytest.raises(ValueError):
        g.public_projection(raw+raw)
    with pytest.raises(ValueError):
        g.public_projection(raw.replace(b'"capacity":34',b'"capacity":0'))
    spaces = {r["room"]:r for r in g.spaces()}
    assert spaces["Wheeler 300"]["nominal_seats"]==49
    assert spaces["The Gateway Building B1026"]["nominal_seats"]==34
    assert spaces["Cory 117"]["nominal_seats"] is None
    assert all(s["authorized_capacity"] is None for s in spaces.values())


def test_preserve_registration_and_frozen_bounds():
    base = list(g.ext.meetings())
    rows = list(g.enhanced(base))
    assert len(rows)==len(base)==1180
    assert all(all(t[k]==v for k,v in prior.items()) for prior,t in zip(base,rows))
    by_ccn = {t["ccn"]:t for t in rows}
    for ccn in ("29119","29134"):
        assert by_ccn[ccn]["combined_nominal_seats"]==by_ccn[ccn]["historical_limit"]==34
        assert by_ccn[ccn]["nominal_ceiling"] is None
    for ccn in ("29745","29746"):
        assert by_ccn[ccn]["combined_nominal_seats"]==49
        assert by_ccn[ccn]["historical_limit"]==48
    assert by_ccn["29727"]["combined_nominal_seats"] is None
    assert by_ccn["29727"]["historical_limit"]==30
    assert sum(s["historical_limit_over_space"] is True for s in g.linked(base))==8
    conflict, = g.enhanced([dict(by_ccn["29119"],nominal_ceiling=35)])
    assert conflict["inconsistent_nominal_seats"] and conflict["combined_nominal_seats"] is None


def test_registration_different_from_attendance():
    rows = list(g.discussion_activities())
    assert [t["candidate_ccn"] for t in rows]==[None,"29119","29418",None,"29567","29566"]
    assert not any(t["verified_registration_mapping"] for t in rows)
    policy = g.course_policy()
    assert policy["lecture_drops"]==4 and policy["lecture_attendance_required"]
    assert policy["discussion_attendance_recorded"] and not policy["discussion_attendance_required"]
    assert policy["discussion_registration_waived"] is None
