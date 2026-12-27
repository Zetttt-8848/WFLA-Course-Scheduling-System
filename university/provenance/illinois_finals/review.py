"""Reconcile visible course and exam panels before examining hypothetical registrations."""

from __future__ import annotations

from collections import Counter
from datetime import datetime
from pathlib import Path
import re

from ..relocations.review import NONE, digest, official, read, require
from .calendar import fixed_event, instruction_days, meeting, quizzes, shared, weekly_overlap
from .fetch import PREFIX

HERE = Path(__file__).resolve().parent
FROZEN = {
    "courses.json": "9ac24ad6fba37e52ed9d7d4d5e47e39dfae13dbd79c42d4d5bfe8f5d21639ac6",
    "panels.json": "06c8f1204a22855464dc5d67e3865cf4a3f427c1ef15b838c14851652c4fc95c",
    "academic.json": "c75729f22f4fe42eeff3fc6dfa51a4a614ec5f8898b360ebf88d8da10f879753",
}


def load():
    rows = []
    for name, seal in FROZEN.items():
        x = read(HERE / name)
        require(digest(x) == seal, "Check reviewed " + name)
        rows.append(x)
    return tuple(rows)


def join(courses, panels, academic):
    require(panels["school_id"] == "illinois.edu" and panels["prefix"] == PREFIX, "Check school")
    for name, url in panels["urls"].items():
        if name == "cs124_syllabus":
            require(url == "https://www.cs124.org/syllabus/Fall2026", "Check course syllabus link")
        else:
            require(official("illinois.edu", url), "Review source domain")
    require(courses["during"] == [academic["start"], academic["end"]], "Check instructional dates")
    require(panels["term"] == academic["term"] == "Fall 2026", "Wrong semester")
    require(set(panels["panels"]) == set(panels["observed_at_utc"])
            == set(courses["profiles"]) | {"ASTR/100"}, "Missing checked course")
    lectures, counts = {}, {}
    for course, rows in courses["profiles"].items():
        require(re.fullmatch(r"[A-Z]+/\d{3}", course), "Course path")
        require(len(rows) == len({tuple(r[:-1]) for r in rows}), "Duplicate course profile")
        for row in rows:
            kind, _, _, _, _, crn, section, n = row
            require(type(n) is int and n > 0, "Non-positive section count")
            if kind != "external":
                meeting(row)
            if crn:
                require(kind == "lec" and n == 1 and crn not in lectures and section,
                        "Duplicate or bad lecture key")
                lectures[crn] = (course, row)
        counts[course] = sum(r[-1] for r in rows)
    slots = {k: fixed_event(clock, academic) for k, clock in panels["windows"].items()}
    primary, backup, unkeyed = {}, {}, []
    clock_map = {(d, t): w for d, t, w in panels["official_guideline_subset"]}
    standard = []
    use = set()
    totals = Counter()
    for course, exams in panels["panels"].items():
        datetime.strptime(panels["observed_at_utc"][course], "%H:%M")
        require(exams is None or len(exams) == len(set(map(tuple, exams))) > 0, "Bad exam rows")
        for section, crn, window, kind, place in exams or ():
            require(kind in {"combined", "arranged", "conflict", "non_combined"}
                    and window in slots and place in panels["room_sets"], "Check exam signature")
            require(type(panels["room_sets"][place]) is int and panels["room_sets"][place] > 0,
                    "Bad room count")
            totals[kind] += 1
            use.add((course, kind, window, place))
            if crn == "ALL" or crn not in lectures:
                require(section == "ALL" and crn == "ALL" and kind == "conflict",
                        "Missing lecture join key")
                unkeyed.append([course, section, crn, window, kind])
                continue
            source, row = lectures[crn]
            require(source == course and row[6] == section, "Course or section mismatch")
            bucket = backup if kind == "conflict" else primary
            require(crn not in bucket, "Ambiguous date")
            bucket[crn] = window
            if kind == "non_combined":
                standard.append(dict(course=course, crn=crn, actual=window,
                                     predicted=clock_map[(row[2][0], row[3][:5])]))
    require(set(lectures) == set(primary), "Missing primary exam for a joined lecture")
    orientation, = [k for k, (subject, _) in lectures.items() if subject == "CS/100"]
    periods = Counter("MTWRF"[d.weekday()] for d in instruction_days(academic))
    comparisons = []
    for crn, (course, row) in sorted(lectures.items()):
        if not course.startswith("MATH/"):
            continue
        a = lectures[orientation][1]
        repeat = weekly_overlap(a, row)
        final = shared(slots[primary[crn]], slots[primary[orientation]])
        extra = {day for day, _ in meeting(a)} & {day for day, _ in meeting(row)}
        require(len(extra) <= 1, "Recheck weekly conflict expansion")
        comparisons.append(dict(course=course, section=row[6], crn=crn, pattern_minutes=repeat,
                                potential_repeats=sum(periods[d] for d in extra) if repeat else 0,
                                avoid_grainger="avoid_grainger" in row[4], exam_minutes=final,
                                additional_overlap=bool(final and not repeat),
                                conflict_label=backup.get(crn)))
    return dict(class_rows=counts, guideline_check=standard, printed_rows=dict(sorted(totals.items())),
                with_scheduled_panel=sum(v is not None for v in panels["panels"].values()),
                signatures=len(use), unique_times=len(set(t[2] for t in use)), non_joined=sorted(unkeyed),
                primary_by_lecture=primary, alternatives_by_lecture=backup,
                comparisons=comparisons, total_weekdays=sum(periods.values()))


def observation():
    courses, panels, academic = load()
    return dict(schema=panels["schema"], school_id=panels["school_id"], term=panels["term"],
                digests=FROZEN, panels=panels, course_profiles=courses, academic=academic,
                joined=join(courses, panels, academic), timed_quizzes=quizzes(academic),
                evidence_type="real_partial", holdout_eligible=False, status="reference_only",
                verified_students=None, confirmed_permissions=None, **NONE)


def progress_rows():
    obs = observation()
    j = obs["joined"]
    yield dict(school_id=obs["school_id"], term=obs["term"], scenario_id="public_cs_exam_crosswalk",
               run_id=obs["schema"], status=obs["status"], evidence_type=obs["evidence_type"],
               coverage=dict(class_rows=sum(j["class_rows"].values()), panels=len(obs["panels"]["panels"]),
                             printed_exam_rows=sum(j["printed_rows"].values()),
                             lecture_joins=len(j["primary_by_lecture"]),
                             cs124_quiz_labels=obs["timed_quizzes"]["labels"]),
               blocker="lecture_times_and_exam_panels_lack_registration_demands_and_authorizations",
               artifact_path="university/provenance/illinois_finals/README.md", **NONE)
