"""Conditional UCSD Fall 2026 exam screens, no enrollment or timetable editing.

Department MI reservations, course announcements and generic final templates
are intentionally distinct. No guessed clock enters the observed columns.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import date, timedelta
from itertools import combinations
import json
from pathlib import Path

from . import san_diego as cse, torrey_classes as sites, torrey_math as math, torrey_testing as ttc

CHECKED = "2026-12-26"
SOURCES = {
    "senate": sites.SENATE,
    "calendar":"https://blink.ucsd.edu/instructors/resources/academic/calendars/2026.html",
    "formula":"https://blink.ucsd.edu/instructors/academic-info/exams/schedule.html",
    "about":"https://blink.ucsd.edu/instructors/academic-info/exams/about.html",
    "responsibility":"https://blink.ucsd.edu/instructors/academic-info/exams/responsibilities.html",
    "math":math.URL,
}
# Fall only. Hours 07 through 20, full/half hour starts. Each code specifies
# weekday and one of four final windows. There are TWO Saturdays in this term.
_MATRIX = {
    "MWF":"M0 M0 W0 F0 T1 R1 M1 W2 F2 T2 R3 M3 W3 W3".split(),
    "TR": "T0 T0 R0 S0 W1 F1 S1 R2 M2 S2 F3 T3 T3 T3".split(),
}
_WINDOWS = (("08:00","11:00"), ("11:30","14:30"), ("15:00","18:00"), ("19:00","22:00"))
_WEEK = tuple(date(2026,12,5)+timedelta(days=i) for i in range(8))
MODES = ("department", "ttc_pending", "course_windows")


def template(days, start):
    """Generic, non-year-specific rule applied to this year's examination interval."""
    if days not in _MATRIX or start not in {f"{h:02}:{m}" for h in range(7,21) for m in ("00","30")}:
        return None
    day, slot = _MATRIX[days][int(start[:2])-7]
    dates = [d.isoformat() for d in _WEEK if "MTWRFSU"[d.weekday()] == day]
    begin, end = _WINDOWS[int(slot)]
    return dict(dates=dates, start=begin, end=end, day=day, source=SOURCES["formula"],
                source_updated="2026-12-18", calendar=SOURCES["calendar"], period="fall",
                confirmed_for_section=None)


def _overlap(a,b):
    return max(a["start"],b["start"]) < min(a["end"],b["end"])


def _final(course, sid, section, days, start, source, event):
    model = template(days,start)
    if course in ttc.COURSES:
        result = "ttc_no_common_appointment"
    elif not model:
        result = "no_exact_weekday_template"
    elif not event:
        result = "template_only"
    elif event["date"] not in model["dates"]:
        result = "date_differs"
    elif event["start"] is None:
        result = "date_only_agrees"
    elif (event["start"],event["end"]) == (model["start"],model["end"]):
        result = "clock_agrees"
    else:
        result = "clock_differs"
    return dict(course=course, id=sid, section=section, days=days, lecture_start=start,
                schedule=source, template=model, announced=event, comparison=result,
                appointment_confirmed=None, seat_available=None)


def examples():
    """Only courses with separate evidence, one row per lecture key."""
    events = {parent:r for r in sites.assessments() if r["role"] == "final"
              for parent in r["candidate_parents"]}
    for r in sites.components():
        if r["component"] == "LE":
            yield _final(r["course"],r["id"],r["section"],r["days"],r["start"],
                         r["schedule"],events[r["id"]])
    finals = {(r["course"],r["section"]):r for r in cse.events() if r["role"] == "final"}
    for r in cse.meetings():
        if r["component"] == "lecture":
            yield _final(r["course"],None,r["section"],r["days"],r["start"],r["source"],
                         finals[r["course"],r["section"]])


def _finals(components):
    evidence = list(examples())
    known = {e["id"]:e["announced"] for e in evidence if e["id"]}
    for r in components:
        if r["component"] != "LE" or r["status"] == "canceled" or not r["start"]:
            continue
        yield _final(r["course"],r["id"],r["section"],r["days"],r["start"],r["source"],known.get(r["id"]))
    yield from (e for e in evidence if e["id"] is None)


def final_review(path):
    """All noncanceled LE with clock, even if lecture room pending, plus CSE examples."""
    yield from _finals(math.sections(path))


def _apply_mode(rows, mode):
    if mode not in MODES:
        raise ValueError("Select department, ttc_pending or course_windows")
    alternate = {r["date"]:r for r in sites.assessments()
                 if r["course"] == "MATH 142A" and r["role"] == "midterm"}
    for item in rows:
        if mode != "department" and item["course"] in ttc.COURSES:
            # Appointment still required but the individual slot is not known.
            continue
        copy = dict(item, basis="department_mi_window", department_end=item["end"])
        if mode == "course_windows" and item["course"] == "MATH 142A":
            replacement = alternate[item["date"]]
            if item["parent_id"] not in replacement["candidate_parents"] or item["start"] != replacement["start"]:
                raise ValueError("Review 142A alignment")
            copy.update(end=replacement["end"], basis="coordinated_mi_window",
                        additional_source=replacement["source"], group_review=replacement["group_review"])
        yield copy


def _edges(events, components):
    def edge(a,b,kind):
        return dict(date=a["date"],kind=kind, left_id=a["parent_id"],right_id=b.get("parent_id",b.get("id")),
                    courses=(a["course"],b["course"]), overlap_start=max(a["start"],b["start"]),
                    overlap_end=min(a["end"],b["end"]), sources=[a.get("additional_source",a["source"]),
                    b.get("additional_source",b["source"])], confirmed_clash=None)
    for a in events:
        for b in components:
            if a["course"] != b["course"] and a["date"] in b["projected_dates"] and _overlap(a,b):
                yield edge(a,b,"mi_component")
    for a,b in combinations(events,2):
        if a["course"] != b["course"] and a["date"] == b["date"] and _overlap(a,b):
            yield edge(a,b,"mi_mi")


def _review_data(rows):
    # Reuse the frozen P50 transformations; do not reload the room ledger and
    # recompute hundreds of dates for each operation on the same approved input.
    records = [r for r in rows if not r["review_fields"]]
    opts = [r for r in math._choices(rows) if r["status"] == "regular_times_only"]
    events = [ev for row in rows if row["status"] != "canceled" for ev in math._special(row)]
    return records,opts,events


def overlaps(path, *, mode="department"):
    records,_,events = _review_data(list(math.sections(path)))
    yield from _edges(list(_apply_mode(events,mode)),records)


def _pair_checks(records,options,edges):
    # Exact enumeration of two different-course P50 prefix candidates. Compute
    # weekly and MI intersections independently before attributing removals.
    known = {r["id"]:r for r in records}
    dates = {r["id"]:set(r["projected_dates"]) for r in records}
    by_kind = {k:set() for k in ("mi_component","mi_mi")}
    for r in edges:
        by_kind[r["kind"]].add(tuple(sorted((r["left_id"],r["right_id"]))))
    for a,b in combinations(options,2):
        if a["course"] == b["course"]:
            continue
        pairs = [tuple(sorted((x,y))) for x in a["ids"] for y in b["ids"]]
        weekly = any(_overlap(known[x],known[y]) and not dates[x].isdisjoint(dates[y]) for x,y in pairs)
        reason = tuple(k for k,blocked in by_kind.items() if not blocked.isdisjoint(pairs))
        yield dict(courses=(a["course"],b["course"]), options=(a["ids"],b["ids"]),
                   regular_overlap=weekly, midterm_overlaps=reason, extra_flag=(not weekly and bool(reason)),
                   confirmed_enrollment=None)


def option_pairs(path, *, mode="department"):
    records,opts,events = _review_data(list(math.sections(path)))
    yield from _pair_checks(records,opts,_edges(list(_apply_mode(events,mode)),records))


def audit(path):
    rows = list(math.sections(path))
    components,opts,events = _review_data(rows)
    finals = list(_finals(rows))
    report = dict(screened_components=len(components), prefix_options=len(opts),
                  final_review_lecture_keys=len(finals),
                  final_review=dict(Counter(r["comparison"] for r in finals)), modes={})
    for mode in MODES:
        observed = list(_apply_mode(events,mode))
        edges = list(_edges(observed,components))
        totals,losses = Counter(),Counter()
        for row in _pair_checks(components,opts,edges):
            totals["different_course_pairs"] += 1
            if row["regular_overlap"]:
                totals["regular_overlaps"] += 1
            elif row["extra_flag"]:
                losses["+".join(row["midterm_overlaps"])] += 1
            else:
                totals["no_detected_intersection"] += 1
        report["modes"][mode] = dict(mi_parent_windows=len(observed),
            edges_by_date_and_id=dict(Counter(r["kind"] for r in edges)),
            unique_id_pairs=len({tuple(sorted((r["left_id"],r["right_id"]))) for r in edges}),
            pair_counts=dict(totals), new_flags_by_overlap=dict(losses), new_flags=sum(losses.values()),
            actual_conflicts=None)
    return report


def summary():
    return dict(checked=CHECKED,sources=SOURCES.copy(), exam_week=(_WEEK[0].isoformat(),_WEEK[-1].isoformat()),
                senate_version="2026-02-23", in_class_mi_upper="scheduled_class_length",
                out_of_class_mi_max_minutes=120, nonlab_final_max_minutes=180,
                conflicting_exam_registration_justifies_rescheduling=False,
                examples=dict(Counter(r["comparison"] for r in examples())), confirmed_seat=None)


def progress_rows():
    yield dict(school_id="ucsd.edu", term="2026-fall", scenario_id="ucsd_exam_reference_checks",
               run_id="torrey-exams-v1-20261226", evidence_type="real_partial", status="reference_only",
               artifact_path="university/policies/TORREY_EXAMS.md",
               blocker="actual_appointment_lecture_packages_and_overrides_unknown", coverage=summary())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path)
    args = parser.parse_args()
    result = summary()
    if args.csv:
        result["local"] = audit(args.csv)
    print(json.dumps(result, indent=2))
