import pytest

from .berkeley import cases, inventory, meetings, review, review_spaces, sections, summarize
from .berkeley_extract import parse_slot


def test_census_and_quarantined_intervals():
    rows = list(sections())
    assert len(rows) == len({r["ccn"] for r in rows}) == 775
    assert all(r["eligibility_verified"] is None and r["seat_available"] is None for r in rows)
    assert [r["ccn"] for r in rows if r["state"] == "review_999"
            and r["meetings"]] == ["29604", "29605", "29606"]
    stats = summarize()
    assert stats["states"] == {"timed": 724, "review_999": 46, "unresolved": 5}
    assert stats["usable_intervals"] == 732
    assert stats["quarantined_999_clocks"] == 3
    assert stats["matched_class_search"] == 9
    assert stats["regular_candidate_dates"] == 258
    assert stats["identical_slot_room_sets"] == 135
    assert stats["with_odac_maximum"] == 416


def test_meeting_alignment_and_dates():
    assert parse_slot("MoWeFr 08:00-08:59") == ("MWF", "08:00", "08:59")
    with pytest.raises(ValueError):
        parse_slot("Th 14:00-13:59")
    with pytest.raises(ValueError):
        parse_slot("ThTh 10:00-11:59")
    slots = list(meetings())
    assert [r["room"] for r in slots if r["ccn"] == "30272"] == [
        None, "Physics Building 3"]
    for r in slots:
        if r["state"] != "timed":
            assert r["days"] is r["start"] is r["end"] is r["room"] is None
        if r["case"]:
            assert r["first"] == "2026-08-26" and r["last"] == "2026-12-11"
            assert r["regular_dates"] and max(r["regular_dates"]) <= "2026-12-04"
            assert not set(r["regular_dates"]).intersection(
                {"2026-09-07", "2026-11-11", "2026-11-25", "2026-11-26", "2026-11-27"})
        else:
            assert r["first"] is r["last"] is r["regular_dates"] is None


def test_lecture_policy_and_placeholders_are_separate():
    registered = list(sections())
    known = {r["ccn"]: r for r in cases()}
    assert known["29147"]["conflict"] == "permitted"
    assert known["28976"]["conflict"] == "only_if_no_alternate_needed"
    assert known["29078"]["conflict"] == "prohibited"
    assert known["29182"]["section_max"] == 0
    assert known["29078"]["section_max"] == 481
    for r in known.values():
        for label in r.get("placeholders", []):
            matched = [s for s in registered if (s["section"], s["course"]) == (label, r["course"])]
            assert len(matched) == 1 and matched[0]["state"] == "review_999"


def test_program_phase_standing():
    def check(ccn, program, phase="phase1", **kwargs):
        return review(ccn, program=program, phase=phase, **kwargs)["checks"]

    assert "waitlist_only" in check("29086", "lns_undeclared", terms=2)
    assert "check_reservations" in check("29086", "lns_undeclared", terms=3)
    assert "check_reservations" in check("29086", "lns_undeclared", terms=4)
    assert "verify_terms_in_attendance" in check("29086", "lns_undeclared")
    assert "check_waitlist_position" in check("29086", "lns_undeclared", "adjustment", terms=5)
    assert "program_block_enroll_and_waitlist" in check("29121", "other_major")
    assert "verify_negotiated_data_science_seats" in check("29078", "data_science")
    assert "check_reserved_group_and_first_class_day" in check("29087", "visiting")
    assert "ug_version_only" in check("29182", "EECS", "adjustment")
    assert "verify_shared_course_label" in check("29470", "other_major")
    assert "outside_ee_waitlist_guideline" in check("29224", "other_major")
    assert "waitlist_only" in check("29224", "other_coe")
    assert "college_late_change_review" in check("29147", "CS", "post_adjustment")
    with pytest.raises(ValueError):
        check("29086", "lns_undeclared", terms=True)


def test_prerequisites_and_credit():
    def check(ccn, **kwargs):
        return review(ccn, program="EECS", phase="phase2", **kwargs)["checks"]

    assert "verify_prerequisite" in check("29724")
    assert "missing_listed_prerequisite" in check("29724", completed=[])
    assert "verify_grade" in check("29724", completed=["MATH 54"])
    assert "below_stated_grade" in check("30616", completed=["COMPSCI 188"],
                                          grades={"COMPSCI 188": "B+"})
    assert "below_stated_grade" not in check("30616", completed=["COMPSCI 188"],
                                              grades={"COMPSCI 188": "A-"})
    assert "missing_listed_prerequisite" in check("30616", completed=["COMPSCI C182"])
    assert "credit_exclusion" in check("29147", completed=["COMPSCI W61A"])
    with pytest.raises(ValueError):
        check("29724", grades={"MATH 54": "A"})


def test_nominal_room_does_not_certify_seats():
    spaces = list(inventory())
    assert len({r["room"] for r in spaces}) == len(spaces) == 177
    assert all(r["available"] is None for r in spaces)
    sched = {r["ccn"]: r for r in meetings() if r["case"]}
    hall = sched["29147"]["room_evidence"]
    assert len(hall) == 1
    assert hall[0]["maximum"] == 744 and hall[0]["standard"] == 741
    assert sched["29147"]["section_max"] == 1400
    assert sched["29078"]["room_evidence"][0]["maximum"] == 481
    assert sched["34231"]["room_evidence"][0]["bcal"] == 52
    flags = review_spaces()
    assert any(r["ccn"] == "29147" for r in flags["indexed_limit_above_maximum"])
    assert any(r["room"] == "Wheeler 102" for r in flags["standard_above_maximum"])
    paired = next(r for r in flags["same_weekly_tuple"] if "29078" in r["ccns"])
    assert paired["cs_mezzanine_pair"] and paired["verified_joint_session"] is None
