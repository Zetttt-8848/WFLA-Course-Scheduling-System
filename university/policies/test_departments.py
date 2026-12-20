from .departments import UF, GU, UCI, WU, VU, records, meetings, review, summarize, progress_rows


def test_scopes_and_visitor_exclusion():
    assert len(list(progress_rows())) == 5
    expected = {UF: (74, 100), GU: (18, 18), UCI: (21, 19), WU: (28, 28), VU: (272, 0)}
    for school, (n, k) in expected.items():
        assert len(list(records(school))) == n and len(list(meetings(school))) == k
        assert all(r["seat_available"] is None and r["eligibility_verified"] is None
                   and r["first"] is None and r["last"] is None for r in records(school))
    assert len(list(meetings(VU, include_visit_options=True))) == 271
    opts = list(records(VU))
    assert sum(r["term_basis"] == "explicit" for r in opts) == 34
    assert [r["clock_anomaly"] for r in opts if not r["intervals"]] == ["end_before_start"]
    assert next(r for r in opts if r["course"] == "ECE 4353")["room_capacity"] == 66
    assert all(r["role"] == "visitor_option" and not r["section_max"] for r in opts)


def test_florida_schedule_disagreement_and_credit_threshold():
    rows = {r["number"]: r for r in records(UF)}
    assert len(rows) == 74 and sum(r["ug_catalog"] for r in rows.values()) == 54
    assert rows["23999"]["clock_anomaly"] == "weekday_conflict" and not rows["23999"]["intervals"]
    assert rows["27509"]["detail_verification"].endswith("confirms_27509")
    assert [i["days"] for i in rows["27509"]["intervals"]] == ["T", "R"]
    assert summarize(UF)["detail_link_alerts"] == 1
    assert review(UF, "ISS 4910", major="PPEL")["checks"] == []
    assert review(UF, "ISS 4920", year=1, major="Great Books")["checks"] == ["outside_stated_year"]
    assert review(UF, "ISS 4931", qualifying_credits=3)["checks"] == ["insufficient_subject_credits"]


def test_irvine_priority_and_common_instruction_are_not_corequisites():
    dual = [r for r in meetings(UCI) if r["level"] == "dual_level"]
    assert len(dual) == 1
    assert dual[0]["conditions"]["reciprocal"] and dual[0]["day_basis"] == "tt_interpretation"
    assert review(UCI, "CEE 121", prior=["ENGRCEE 11", "ENGRCEE 81A"], major="Other")["checks"] == [
        "no_listed_priority"]
    r = review(UCI, "STATS 67", prior=["AP_Calculus_BC_4_or_higher"], concurrent=["STATS 120B"])
    assert "no_credit_after_or_with" in r["checks"] and not r["eligibility_verified"]


def test_georgetown_and_washu_sequences():
    assert review(GU, "SOCI 3901", year=2, petition_basis="junior_to_capitol_campus")["checks"] == [
        "verify_petition_approval"]
    assert review(GU, "SOCI 4961", prior=["SOCI 3901", "SOCI 3902"],
                  concurrent=["SOCI 3903"])["checks"] == [
        "concurrent_not_permitted", "missing_prior_courses"]
    assert len([r for r in meetings(GU) if r["course"] == "SOCI 4961"]) == 2
    assert review(WU, "ANTHRO 4960", year=4)["conditions"]["credit_to_major_limit"] == 3
