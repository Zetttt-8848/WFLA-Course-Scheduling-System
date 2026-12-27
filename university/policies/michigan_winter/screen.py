"""Conditional weekly overlap and exam candidates. No enrolled students are inferred."""
from __future__ import annotations

from collections import Counter
from itertools import combinations, product

from ...catalogs.verify import require
from . import calendar

SHARED_LABELS = frozenset(("PHYSICS 150","BIOPHYS 150"))


def minutes(t):
    h,m = map(int,t.split(":"))
    return h*60 + m


def intervals(row):
    for when in row["intervals"]:
        for day in when["days"]:
            yield day, minutes(when["start"]), minutes(when["end"])


def compare_courses(a,b):
    if a["course"] == b["course"]:
        return "same_course"
    if {a["course"],b["course"]} == SHARED_LABELS:
        return "joint_label"
    return "different_courses"


def candidate_exam_overlap(e1,e2):
    if not e1["date"] or not e2["date"]:
        return None
    return e1["date"] == e2["date"] and max(e1["start"],e2["start"]) < min(e1["end"],e2["end"])


def pair(a,b,exam_map):
    require(calendar.key(a)[:2] == calendar.key(b)[:2] == (calendar.SCHOOL,calendar.TERM)
            and calendar.key(a) != calendar.key(b),"Two distinct Winter sections required")
    shared, overlap, edges = 0,0,[]
    for (d,s,e),(d2,s2,e2) in product(intervals(a),intervals(b)):
        if d == d2:
            shared += 1
            signed = max(s,s2)-min(e,e2)
            if signed < 0:
                overlap -= signed
            else:
                edges.append(signed)
    joint_exam = candidate_exam_overlap(exam_map[a["class_id"]],exam_map[b["class_id"]])
    if overlap:
        category = "weekly_overlap"
    elif joint_exam:
        category = "exam_candidate_only"
    elif joint_exam is None:
        category = "incomplete_exam_evidence"
    else:
        category = "no_overlap_seen"
    return dict(a=a["class_id"],b=b["class_id"],course_a=a["course"],course_b=b["course"],
                relation=compare_courses(a,b),shared_weekdays=shared,
                overlap_minutes=overlap,minimum_nonoverlap_gap=min(edges,default=None),
                same_exam_window=joint_exam,category=category,common_dates=None,co_enrollment=None,
                possible_transfer=None,hard_violation=None,actual_recovery=None)


def analyze(rows):
    rules = calendar.exam_tables()
    exam_map = {r["class_id"]:calendar.exam(r,rules) for r in rows}
    pairs = [pair(a,b,exam_map) for a,b in combinations(rows,2)]
    different = [p for p in pairs if p["relation"] == "different_courses"]
    examples = [p for p in different if p["category"] == "exam_candidate_only"]
    links = list(calendar.links(rows))
    details = dict(school_id=calendar.SCHOOL, term=calendar.TERM, checked=calendar.source()["checked"],
                   reference_type="real_partial", courses=len({r["course"] for r in rows}),
                   distinct_sections=len(rows), weekly_patterns=sum(len(r["intervals"]) for r in rows),
                   weekly_occurrences=sum(len(list(intervals(r))) for r in rows),
                   legends=dict(Counter(r["legend"] for r in rows)),
                   mode_codes=dict(Counter(r["mode_code"] for r in rows)),
                   enrollment_link_candidates=links,
                   exam_basis=dict(Counter(r["basis"] for r in exam_map.values())),
                   section_pairs=len(pairs), relations=dict(Counter(p["relation"] for p in pairs)),
                   different_course_screen=dict(Counter(p["category"] for p in different)),
                   different_course_zero_gap_no_weekly_overlap=sum(
                       p["overlap_minutes"] == 0 and p["minimum_nonoverlap_gap"] == 0 for p in different),
                   school_year_comparison=calendar.compare(rows), co_enrollment=None, approved_alternates=None,
                   travel=None, student_load=None, instructor_load=None, actual_cancellations=None, recovery=None,
                   actual_timetable=None, N=None, K=None, hard_violations=None, pass_95=None)
    return details,list(exam_map.values()),examples,pairs
