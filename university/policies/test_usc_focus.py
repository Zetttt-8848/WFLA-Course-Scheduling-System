from collections import Counter

from . import usc_focus as f, usc_final_source


def test_discrete_methods_and_other_quizzes():
    links = list(f.candidate_links("CSCI 170", order_only=True))
    assert len(links) == 10 and {r["tier"] for r in links} == {"adjacent_lectures_ambiguous"}
    assert Counter(r["lecture"] for r in links) == {"30121": 5, "29953": 5}
    assert {r["quiz"] for r in links} == {"30027"}
    assert all(r["pair_authorized"] is None for r in f.candidate_links())
    assert len(list(f.candidate_links("CSCI 201"))) == 5
    assert len(list(f.candidate_links("CSCI 270"))) == 2
    quizzes = {s["section"]: s for s in f.meetings() if s["component"] == "Quiz"}
    assert {k: v["clock_status"] for k, v in quizzes.items()} == {
        "30027": "reserved_quiz", "30028": "tba", "30029": "tba", "28645": "blank"}
    assert all(s["actual_focus_minutes"] is s["attendance_dates"] is None for s in quizzes.values())
    assert [quizzes["30027"][k] for k in ("days", "start", "end")] == ["T", "19:00", "20:50"]


def test_component_bottlenecks_and_permission_bounds():
    m = {r["course"]: r for r in f.course_metrics()}
    assert m["CSCI 201"]["pool_bound"] == 159 and m["CSCI 270"]["pool_bound"] == 240
    assert m["ENGR 102"]["public_denominators"] == {"Lecture": 388, "Discussion": 384, "Quiz": 350}
    assert m["ENGR 102"]["order_scenario_bound"] == 350
    assert [len(b["children"]) for b in m["ENGR 102"]["order_blocks"]] == [6, 6, 4]
    assert [m["MATH 125"][k] for k in ("pool_bound", "order_scenario_bound")] == [562, 561]
    assert [len(list(f.candidate_links("MATH 125", order_only=a))) for a in (False, True)] == [276, 23]
    assert all(v["verified_capacity"] is None and v["verified_pairs"] is None for v in m.values())
    assert m["MATH 125"]["order_blocks"][-1] == {
        "lectures": ["39498"], "children": ["39499"], "lecture_sum": 49, "child_sum": 25}
    assert all(not a["all_times_displayed"] for a in f.candidate_links("ENGR 102"))


def test_writing_discrepancies_and_conditions():
    info = next(f.progress_rows())["coverage"]
    assert info["sections"] == 361 and info["rule_cards"] == 17
    assert info["above_department_max"] == ["66820"]
    assert set(r["section"] for r in f.clearance_rows() if not r["same_id_in_course"]) == {"65302","65044","65301"}
    for code, n, limit in [("WRIT 150", 162, 15), ("WRIT 340", 125, 19)]:
        rows = list(f.meetings(code))
        assert len(rows) == n and all(r["department_max"] == limit and r["fixed"] for r in rows)
        assert all(r["registration_verified"] is None and r["units_min"] == 4.0 for r in rows)
    assert len([s for s in f.meetings() if s["clearance_reference"]]) == 7
    assert all(c["individual_permission"] is None and "usc.edu/" in c["source"] for c in f.rule_cards())
    test, = [r for r in f.rule_cards("MATH 125") if r["action"] == "placement_path"]
    assert test["all_strict_gt"] == {"algebra":20, "exponential_logarithms":6, "trigonometry":6}


def test_exception_rows_and_hypothetical_pair_overlap():
    assert usc_final_source.parse_row("Computer Science 102, 103, 104, 201", "Saturday, December 12",
                                      "11:00 AM – 1:00 PM")[1:3] == ["11:00", "13:00"]
    assert usc_final_source.parse_row("Spanish 120", "Saturday, December 12",
                                      "12:00 – 2:00 PM")[1:3] == ["12:00", "14:00"]
    records = {e["course"]: e for e in f.exam_events()}
    assert len(records) == 68 and [k for k, e in records.items() if not e["listed_course"]] == ["BUAD 311T"]
    assert records["CHEM 105A"]["published_number"] == "105a"
    assert all(e["attendance_verified"] is None and e["section"] is None for e in records.values())
    report = f.exam_review(["CSCI 170", "CSCI 270", "CSCI 170", "WRIT 340"])
    assert report["overlap"] == [dict(courses=["CSCI 170", "CSCI 270"], date="2026-12-16",
                                      two_week_notice="2026-12-02")]
    assert report["unassessed"] == ["WRIT 340"] and report["accommodation"] is None
    report = f.exam_review(["CSCI 102", "CSCI 201", "SPAN 120", "EE 109"])
    assert len(report["overlap"]) == 3 and len(report["more_than_two"]["2026-12-12"]) == 4
    assert not f.exam_review(["SPAN 120", "EE 109"])["overlap"]
