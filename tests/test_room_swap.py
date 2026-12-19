import json
from copy import deepcopy

import pytest

from bridge import analyze, read_csv, resolve_lunch
from wfla.audit import audit
from wfla.io import csv_bytes, timetable_rows
from wfla.room_swap import compare_swap, eligible_lesson_ids, main, screen_swaps, swap_example
from wfla.schema import normalize


def test_independent_room_audit_and_transfer_tradeoff():
    data, result, spec = swap_example()
    snapshot = deepcopy((data, result, spec))
    report = compare_swap(data, result, spec)
    assert (data, result, spec) == snapshot
    assert report["audit"] == [] and report["term"] == "DEMO-P4" and report["day"] == 1
    before, after = report["before"], report["after"]
    assert (before["left_to_right"], before["right_to_left"]) == (16, 15)
    assert (after["left_to_right"], after["right_to_left"]) == (5, 4)
    assert (before["crossings"], after["crossings"]) == (31, 9)
    assert (before["counterflow"], after["counterflow"]) == (15, 4)
    assert (before["student_moves"], after["student_moves"]) == (0, 40)
    assert (before["teacher_moves"], after["teacher_moves"]) == (0, 2)
    assert "A01" not in json.dumps(report)


def test_bridge_matches_actual_wfla_export_and_roster():
    data, result, spec = swap_example()
    rows = read_csv(csv_bytes(timetable_rows(data, result)))
    classes = [{"星期": 1, "年级": 11, "行政班": key, "午餐点": key} for key in ("L1", "R1")]
    lunch = resolve_lunch(data["students"], classes)
    assert lunch == spec["destinations"]
    report = analyze(rows, lunch, spec["zones"])
    assert report["checks"][0]["表内人数"] == 40
    assert report["line"][0]["穿越"] == compare_swap(data, result, spec)["before"]["crossings"]


def test_audit_rejects_stale_or_infeasible_original_and_unavailable_room():
    data, result, spec = swap_example()
    with pytest.raises(ValueError, match="可行解"):
        compare_swap(data, {**result, "status": "UNKNOWN"}, spec)
    # Even a stale cached success cannot bypass the independent audit.
    result["audit"] = []
    data["unavailable"].append(dict(kind="room", resource="R1", day=1, period=4, reason="维护"))
    with pytest.raises(ValueError, match="原课表独立审计"):
        compare_swap(data, result, spec)


def test_copy_is_audited_independently(monkeypatch):
    data, result, spec = swap_example()
    observed = []

    def check(data_, result_, locks):
        observed.append([r["room"] for r in result_["lessons"] if r["id"] in spec["lessons"]])
        return ["候选有冲突"] if len(observed) == 2 else audit(data_, result_, locks)

    monkeypatch.setattr("wfla.room_swap.audit", check)
    with pytest.raises(ValueError, match="候选课表独立审计"):
        compare_swap(data, result, spec)
    assert observed == [["L1", "R1"], ["R1", "L1"]]


def test_teacher_locks_presets_and_special_or_non_p4_rooms():
    data, result, spec = swap_example()
    lock = dict(id="P4-A", teacher="T3-A", room="L1", start=3)
    assert eligible_lesson_ids(data, result) == {"P4-A", "P4-B"}
    assert eligible_lesson_ids(data, result, locks=[lock]) == {"P4-B"}
    with pytest.raises(ValueError, match="锁定"):
        compare_swap(data, result, spec, locks=[lock])
    with pytest.raises(ValueError, match="第四节"):
        compare_swap(data, result, {**spec, "lessons": ["P3-A", "P4-B"]})
    with pytest.raises(ValueError, match="学科课次"):
        compare_swap(data, result, {**spec, "lessons": ["COMMON:TEST", "P4-B"]})
    data["rooms"][0]["types"] = "普通;实验"
    assert eligible_lesson_ids(data, result) == {"P4-B"}
    with pytest.raises(ValueError, match="多功能"):
        compare_swap(data, result, spec)
    data["rooms"][0]["types"] = "普通"
    data["sections"].append(dict(id="C4-A", course="C4", room="L1"))
    assert eligible_lesson_ids(data, result) == {"P4-B"}
    with pytest.raises(ValueError, match="固定"):
        compare_swap(normalize(data), result, spec)


def test_mini_classes_excluded_even_with_only_one_period():
    data, result, spec = swap_example()
    allowed = {f"{group}{i:02}" for group in "AB" for i in (1, 2, 3)}
    data["students"] = [s for s in data["students"] if s["id"] in allowed]
    data["choices"] = [x for x in data["choices"] if x["student"] in allowed]
    for section in result["sections"]:
        section["students"] = [s for s in section["students"] if s in allowed]
    assert not audit(data, result)
    assert not eligible_lesson_ids(data, result)
    with pytest.raises(ValueError, match="迷你班"):
        compare_swap(data, result, spec)


def test_capacity_violated_only_after_exchange():
    data, result, spec = swap_example()
    data["rooms"][0]["capacity"] = 20
    data["courses"][3]["capacity"] = 21
    a, b = [s for s in result["sections"] if s["course"] == "C4"]
    b["students"].append(a["students"].pop())
    assert not audit(data, result)
    with pytest.raises(ValueError, match="容量不足"):
        compare_swap(data, result, spec)


def test_known_building_and_floor_changes_are_distinct_from_uncertainty():
    data, result, spec = swap_example()
    data["rooms"][0]["preference"] = 2
    spec["zones"][0]["楼层"] = "4"
    report = compare_swap(data, result, spec)
    assert report["before"]["room_cost"] == report["after"]["room_cost"] == 2
    assert report["after"]["floor_changes"] == 42
    assert report["before"]["lunch_floor_changes"] == 31
    spec["zones"][1]["楼栋"] = "Y"
    assert compare_swap(data, result, spec)["after"]["building_changes"] == 42
    spec["zones"].pop()
    spec["destinations"].pop()
    after = compare_swap(data, result, spec)["after"]
    assert after["floor_unknown"] == 42 and after["floor_changes"] == 0
    assert after["unknown"] > 0 and after["crossings"] == 0
    assert after["unknown"] + after["stationary"] + after["same_side"] == 40


def test_missing_p3_counts_then_fixed_event_counts_as_origin():
    data, result, spec = swap_example()
    data["config"]["periods_per_day"] = 7
    next(r for r in result["lessons"] if r["id"] == "P3-A")["start"] = 6
    after = compare_swap(data, result, spec)["after"]
    assert (after["student_unknown"], after["teacher_unknown"]) == (20, 1)
    assert after["floor_unknown"] == 21
    data["events"].append(dict(id="VISIT", day=1, period=3, teacher="T3-A", room="L1"))
    data["event_students"].extend(dict(event="VISIT", student=f"A{i:02d}") for i in range(1, 21))
    after = compare_swap(normalize(data), result, spec)["after"]
    assert (after["student_unknown"], after["teacher_unknown"]) == (0, 0)
    assert after["student_moves"] == 40


@pytest.mark.parametrize("spec", [None, {}, {"lessons": ["a", "a"]}, {"lessons": ["a", "b"]},
                                  {"lessons": ["P4-A", "P4-B"], "destinations": [None]}])
def test_bad_request_is_a_clear_value_error(spec):
    data, result, _ = swap_example()
    with pytest.raises(ValueError):
        compare_swap(data, result, spec)


def test_shortlist_only_evaluates_permitted_pairs_and_preserves_reasons():
    data, result, spec = swap_example()
    valid = spec["lessons"]
    wrong = ["P3-A", "P4-B"]
    args = spec["destinations"], spec["zones"]
    report = screen_swaps(data, result, [wrong, valid], *args)
    assert report["accepted"] == [compare_swap(data, result, spec)]
    assert report["rejected"][0]["lessons"] == wrong
    assert "第四节" in report["rejected"][0]["reason"]
    with pytest.raises(ValueError, match="重复"):
        screen_swaps(data, result, [valid, valid[::-1]], *args)
    with pytest.raises(ValueError, match="32"):
        screen_swaps(data, result, [valid] * 33, *args)
    result["locks"] = [dict(id="P4-B", teacher="T3-B", room="R1", start=3)]
    assert eligible_lesson_ids(data, result, locks=[]) == {"P4-A"}
    assert not screen_swaps(data, result, [valid], *args, locks=[])["accepted"]


def test_cli_pair_report_is_local_and_exclusive(tmp_path):
    data, result, spec = swap_example()
    source, saved = tmp_path / "input.json", tmp_path / "result.json"
    source.write_text(json.dumps(data), encoding="utf-8")
    saved.write_text(json.dumps(result), encoding="utf-8")
    pairs, zones = tmp_path / "pairs.csv", tmp_path / "zones.csv"
    classes = tmp_path / "classes.csv"
    pairs.write_text("课次甲,课次乙\nP4-A,P4-B\nP3-A,P4-B\n", encoding="utf-8")
    zones.write_bytes(csv_bytes(spec["zones"]))
    classes.write_text("星期,年级,行政班,午餐点\n1,11,L1,L1\n1,11,R1,R1\n", encoding="utf-8")
    out = tmp_path / "report.json"
    args = ["--data", str(source), "--result", str(saved), "--pairs", str(pairs),
            "--classes", str(classes), "--zones", str(zones), "--out", str(out)]
    assert main(args) == 0
    report = json.loads(out.read_text(encoding="utf-8"))
    assert report["accepted"][0]["before"]["crossings"] == 31
    assert report["accepted"][0]["after"]["crossings"] == 9
    assert len(report["rejected"]) == 1
    with pytest.raises(SystemExit):
        main(args)
    pairs.write_text("课次甲,课次乙\nP3-A,P4-B\n", encoding="utf-8")
    assert main(args[:-1] + [str(tmp_path / "all-rejected.json")]) == 2
