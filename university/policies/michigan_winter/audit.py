"""Re-read the input CSVs. Use minute sets and a second exam lookup for every unordered pair."""
from __future__ import annotations

from collections import Counter, defaultdict
from csv import DictReader
from datetime import datetime
from itertools import combinations
from pathlib import Path

from ...catalogs.verify import require

ROOT = Path(__file__).resolve().parent


def _time(v):
    value = datetime.strptime(v,"%H:%M")
    return value.hour*60 + value.minute


def _exam(info, schedule):
    code = info["course"]
    if code == "BIOPHYS 150":
        code = "BIOPHYSICS 150"
    if ("special",code) in schedule:
        return schedule["special",code]
    if info["component"] not in ("LEC","SEM","REC"):
        return None
    for letter in ("M","T"):
        if letter in info["days"]:
            return schedule.get(("regular",letter+" "+info["start"]))
    return None


def verify(totals, exams, examples, pairs):
    with (ROOT / "winter.csv").open(encoding="utf-8",newline="") as f:
        raw = list(DictReader(f))
    with (ROOT / "exam_facts.csv").open(encoding="utf-8",newline="") as f:
        slots = {(r["basis"],r["key"]):(r["date"],r["starts"],r["ends"]) for r in DictReader(f)}
    by_id = {}
    occupied = defaultdict(lambda:defaultdict(set))
    for row in raw:
        code = row["class_id"]
        by_id.setdefault(code,row)
        for day in row["days"]:
            used = occupied[code][day]
            require(not used, "Check multiple windows on a single class day")
            used.update(range(_time(row["start"]),_time(row["end"])))
    require(len(by_id) == totals["distinct_sections"] == 56 and len(raw) == totals["weekly_patterns"] == 57,
            "Class count")
    require(sum(len(x) for x in occupied.values()) == totals["weekly_occurrences"] == 122,"Day expansion")
    require(len(exams) == len(by_id) and {e["class_id"] for e in exams} == set(by_id),"Exam output population")
    expected = {k:_exam(r,slots) for k,r in by_id.items()}
    for e in exams:
        target = e["date"],e["start"],e["end"]
        require(target == (expected[e["class_id"]] or (None,None,None)), "Exam candidates differ")
        require(e["actual_exam"] is None and e["permission"] is None,"Unknown exam permissions")
        require((e["conflict_period"] is not None) == (e["course"] == "EECS 280"),"Alternate scope")
    indexed = {(p["a"],p["b"]):p for p in pairs}
    require(len(indexed) == len(pairs) == totals["section_pairs"] == 1540,"Pair count")
    classified, excluded = Counter(),Counter()
    zero_gap = 0
    selected = []
    for x,y in combinations(by_id,2):
        require((x,y) in indexed, "Omitted section pair")
        pair = indexed[x,y]
        common = set(occupied[x]) & set(occupied[y])
        minutes = sum(len(occupied[x][d] & occupied[y][d]) for d in common)
        spaces = []
        for d in common:
            left,right = occupied[x][d],occupied[y][d]
            if left.isdisjoint(right):
                spaces.append(max(min(left),min(right)) - min(max(left),max(right)) - 1)
        gap = min(spaces,default=None)
        require((pair["shared_weekdays"],pair["overlap_minutes"],pair["minimum_nonoverlap_gap"])
                == (len(common),minutes,gap),"Weekly overlap or transition mismatch")
        collision = None
        if expected[x] and expected[y]:
            dx,sx,ex = expected[x]
            dy,sy,ey = expected[y]
            collision = dx == dy and not set(range(_time(sx),_time(ex))).isdisjoint(range(_time(sy),_time(ey)))
        require(pair["same_exam_window"] is collision,"Exam overlap mismatch")
        status = "weekly_overlap" if minutes else {
            None:"incomplete_exam_evidence", True:"exam_candidate_only", False:"no_overlap_seen"
        }[collision]
        codes = {by_id[x]["course"],by_id[y]["course"]}
        relation = ("same_course" if len(codes) == 1 else
                    "joint_label" if codes == {"BIOPHYS 150","PHYSICS 150"} else "different_courses")
        require(pair["category"] == status and pair["relation"] == relation, "Category mismatch")
        require(all(pair[k] is None for k in ("possible_transfer","hard_violation","actual_recovery",
                                               "co_enrollment","common_dates")), "Unobserved schedule fact")
        excluded[relation] += 1
        if relation == "different_courses":
            classified[status] += 1
            zero_gap += minutes == 0 and gap == 0
            if status == "exam_candidate_only":
                selected.append(pair)
    require(totals["relations"] == dict(excluded) and totals["different_course_screen"] == dict(classified)
            and totals["different_course_zero_gap_no_weekly_overlap"] == zero_gap, "Summary mismatch")
    require(selected == examples, "Exhaustive exam-only list required")
    require(all(totals[k] is None for k in ("N","K","hard_violations","pass_95","actual_timetable",
                                            "actual_cancellations","co_enrollment","approved_alternates",
                                            "travel","student_load","instructor_load","recovery")),
            "Conditional examination windows are not whole-campus evidence")
