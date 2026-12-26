from collections import Counter
from datetime import datetime, date

import pytest

from . import berkeley_cbtf as p


def test_published_facility_labels_and_windows():
    roster = list(p.roster())
    assert len(roster)==len({r["official_label"] for r in roster})==25
    assert Counter(r["coverage"] for r in roster)=={"window_evidence":8,"component_only":1,"roster_only":16}
    rows = list(p.windows())
    assert len(rows)==len({w["window_id"] for w in rows})==42
    assert len({w["attempt_group"] for w in rows})==39
    assert sum(w["retake"] for w in rows)==16
    assert all(w["specific_reservation"] is w["registered_examinees"] is w["seat_quota"] is None for w in rows)
    assert len({r["source"] for r in rows})==8
    for w in rows:
        assert w["weekday_candidates"]
        if w["opens"]:
            assert datetime.fromisoformat(w["opens"]).date()<date.fromisoformat(w["first"])
        assert all(w["first"]<=d<=w["last"] and date.fromisoformat(d).weekday()<5 for d in w["weekday_candidates"])
    assert p.math51()["lecture_002"].startswith("cbtf") and p.math51()["quiz_weeks"] is None


def test_optional_opportunities_are_not_extra_required_exams():
    retake = [w for w in p.windows() if w["retake"] and w["label"]=="CS 61A"]
    assert len(retake)==4 and len({w["attempt_group"] for w in retake})==1
    assert all(w["explicit_retake_max"]==1 for w in retake)
    assert retake[-1]["opens"]=="2026-11-09T08:00"
    assert retake[-1]["first"]==retake[-1]["last"]=="2026-11-10"
    pool, = [w for w in p.windows() if w["shared_retake_window_without_split"]]
    assert pool["first"]=="2026-12-07" and pool["last"]=="2026-12-11"
    assert sum(w["opens"] is not None for w in p.windows())==20
    assert len(list(p.differences()))==4
    diff, = [d for d in p.differences() if d["syllabus_end"]!=d["calendar_end"]]
    assert diff["calendar_end"]=="2026-12-10" and diff["syllabus_end"]=="2026-12-04"
    assert diff["authoritative_choice"] is None


def test_no_imputed_access_or_change_rule():
    b = p.booking()
    assert b["regular_seats"]==72 and b["reduced_distraction_seats"]==16
    assert b["extended_may_bridge_sessions"] and b["room_alone_verified_capacity"] is None
    assert b["accommodation_submission_min_business_days_before_signup"]==2
    assert b["resolved_threshold"] is None and b["student_profile"] is None
    assert p.self_service(90)["all_texts_allow"]
    assert p.self_service(30)["conflicting"] and p.self_service(89)["conflicting"]
    assert not p.self_service(29)["some_text_allows"]
    with pytest.raises(ValueError):
        p.self_service(30.5)
