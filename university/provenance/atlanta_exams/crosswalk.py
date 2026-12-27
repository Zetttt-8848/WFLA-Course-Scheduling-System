"""Relate dated assessments to public scheduling labels without creating student records."""

from __future__ import annotations

from collections import Counter
from datetime import date
from decimal import Decimal
from itertools import combinations

from ..atlanta_oscar.ledger import FROZEN
from ..atlanta_oscar.review import observed_rows
from .fetch import documents
from .matrix import grouped, load, reconstruct, require
from .policy import minute


def classify(ref, r, matrix, patterns, syllabi):
    course = "MATH " + r["number"]
    first = r["meetings"][0]
    day_slot = first["days"] + " " + "-".join(first["slot"]) if first["days"] and first["slot"] else None
    out = dict(ref=ref, course=course, section=r["section"], campus=r["campus"], pattern=day_slot,
               credits=r["credits"], role=r["kind"], conflict_type=None, final_slot=None,
               graduate_phrase="grad_label" in r["note_labels"],
               directs_undergraduates_elsewhere="ug_redirect" in r["note_labels"],
               eligible=None, is_required=None,
               room_available=None, actual_enrollment=None)
    if r["campus"] != "atlanta":
        return dict(**out, status="other_campus_or_video")
    if r["credits"] is None:
        return dict(**out, status="unresolved_credits")
    credits = Decimal(r["credits"])
    if not credits:
        return dict(**out, status="no_separate_credit")
    if credits < 2:
        return dict(**out, status="manual_low_credit")
    if course in matrix["common"]:
        out.update(conflict_type="common", final_slot=matrix["common"][course])
        return dict(**out, status="common_candidate")
    if r["number"] == "2550" and r["section"] == "A":
        slot = syllabi["2550"]["final"]
        require(patterns.get(day_slot) == [slot], "Review MATH 2550 syllabus and final slot")
        out.update(conflict_type="regular", final_slot=slot)
        return dict(**out, status="section_syllabus_aligned")
    if r["kind"] != "lecture":
        return dict(**out, status="review_schedule_type")
    if len([m for m in r["meetings"] if m["kind"] != "common_exam"]) != 1:
        return dict(**out, status="review_extra_times")
    if not day_slot or day_slot not in patterns:
        return dict(**out, status="unmapped_pattern")
    if len(patterns[day_slot]) != 1:
        return dict(**out, status="ambiguous_pattern")
    out.update(conflict_type="regular", final_slot=patterns[day_slot][0])
    return dict(**out, status="regular_candidate")


def candidates(rows, calendar, syllabi, edition):
    m = reconstruct(calendar, edition)
    patterns = grouped(m)
    items = [classify(k, r, m, patterns, syllabi) for k, r in sorted(rows.items())]
    require(len(items) == len(rows) and len({r["ref"] for r in items}) == len(items),
            "A CRN disappeared or was counted twice")
    return items


def _counts(items):
    return dict(sorted(Counter(items).items()))


def coverage(items):
    mapped = [r for r in items if r["final_slot"]]
    return dict(total=len(items), candidate_crns=len(mapped), statuses=_counts(r["status"] for r in items),
                course_numbers=len({r["course"] for r in mapped}),
                candidate_grad_phrases=sum(r["graduate_phrase"] for r in mapped),
                candidate_slots=_counts(r["final_slot"] for r in mapped),
                distinct_days=len({r["final_slot"][:10] for r in mapped}))


def _ordinary_overlap(a, b):
    if a["pattern"] is None or b["pattern"] is None:
        return None
    d1, s1 = a["pattern"].split()
    d2, s2 = b["pattern"].split()
    u, v = s1.split("-")
    x, y = s2.split("-")
    return bool(set(d1) & set(d2)) and max(u, x) < min(v, y)


def pair_counts(items):
    """Count pairs of candidate CRNs. No claims about actual joint enrollment."""
    mapped = [r for r in items if r["final_slot"]]
    counts = Counter()
    for a, b in combinations(mapped, 2):
        counts["all_candidate_pairs"] += 1
        if a["course"] == b["course"]:
            counts["same_course"] += 1
            continue
        counts["different_course"] += 1
        overlap = _ordinary_overlap(a, b)
        label = "unknown" if overlap is None else "overlap" if overlap else "disjoint"
        counts["first_meetings_" + label] += 1
        if a["final_slot"][:10] == b["final_slot"][:10]:
            counts["same_day"] += 1
            if a["final_slot"] == b["final_slot"]:
                counts["same_slot"] += 1
                counts["same_slot_first_meetings_" + label] += 1
                if a["conflict_type"] != b["conflict_type"]:
                    counts["mixed_common_regular"] += 1
    require(counts["same_slot"] <= counts["same_day"] <= counts["different_course"] and
            2 * counts["all_candidate_pairs"] == len(mapped) * (len(mapped) - 1), "Pair coverage drift")
    return dict(sorted(counts.items()))


def midterm_windows(rows, syllabi, calendar):
    """Keep duration, published window and exact date evidence separate."""
    dates, data = {}, {}
    for n, claim in syllabi.items():
        candidates_for_course = {k: v for k, v in rows.items() if v["number"] == n and
                                 v["campus"] == "atlanta" and Decimal(v["credits"]) > 0}
        if n == "1551":
            require(claim["scope"] == "Section M", "Review MATH 1551")
            candidates_for_course = {k: v for k, v in candidates_for_course.items() if v["section"] == "M"}
        elif n == "2550":
            require(claim["scope"] == "Section A", "Review MATH 2550")
            candidates_for_course = {k: v for k, v in candidates_for_course.items() if v["section"] == "A"}
        elif n == "1554":
            sections = {"A", "B", "D", "E", "F", "HP", "J", "K", "L", "M", "N"}
            candidates_for_course = {k: v for k, v in candidates_for_course.items()
                                     if v["section"] in sections}
        require(candidates_for_course, "Missing syllabus course")
        ordinary = n == "2550"
        if ordinary:
            (source,) = candidates_for_course.values()
            meeting = source["meetings"][0]
            require("W" in meeting["days"], "Review MATH 2550 classroom date")
            day, clock = "W", "-".join(meeting["slot"])
        else:
            day, clock = claim["window"].split()
            for r in candidates_for_course.values():
                times = [m for m in r["meetings"] if m["kind"] == "common_exam"]
                require(len(times) == 1 and times[0]["days"] == day and "-".join(times[0]["slot"]) == clock,
                        "Recheck syllabus and OSCAR windows")
        a, b = clock.split("-")
        window_minutes = minute(b) - minute(a)
        assessment = claim["assessment_minutes"]
        require(assessment is None or 0 < assessment <= window_minutes, "Check assessment duration")
        exams = claim["midterms"]
        dated = claim["dates"]
        if dated is not None:
            require(exams == len(dated) == len(set(dated)) and
                    all("MTWRFSU"[date.fromisoformat(d).weekday()] == day for d in dated),
                    "Listed assessment weekday mismatch")
            dates[n] = dated
        if n == "1553":
            require(claim["final"] == calendar["common"]["MATH 1553"], "MATH 1553 final differs")
        data[n] = dict(scope=claim["scope"], crns=sorted(candidates_for_course),
                       schedule_type="in_class" if ordinary else "assessment_window",
                       count=exams, window=day + " " + clock, window_minutes=window_minutes,
                       assessment_minutes=assessment,
                       total_assessment_minutes=exams * assessment if assessment is not None else None,
                       total_window_minutes=exams * window_minutes,
                       dates=dated, authorized_rooms=None, verified_participants=None)
    common_dates = sorted(set(dates["1553"]) & set(dates["2550"]))
    require(common_dates, "No matching published assessment dates")
    return dict(courses=data, same_published_dates=common_dates)


def compare_sources():
    calendar, rows = load(), observed_rows()
    syllabi = documents()["documents"]
    newer = candidates(rows, calendar, syllabi, "september")
    earlier = candidates(rows, calendar, syllabi, "april")
    return dict(oscar_digest=FROZEN, coverage=coverage(newer), earlier=coverage(earlier),
                updated_candidates=[a["ref"] for a, b in zip(newer, earlier, strict=True)
                                    if a["final_slot"] != b["final_slot"]],
                dates=midterm_windows(rows, syllabi, calendar), items=newer)
