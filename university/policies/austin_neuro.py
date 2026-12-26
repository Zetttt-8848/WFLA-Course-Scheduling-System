"""UT Austin P86: first-fall Neuroscience + Computer Science advising path.

This is a scoped evidence screen. It does not enroll anyone, grant priority, or
test unobserved holds, live seats, and amendments. Never pass private student data.
"""
from __future__ import annotations

from collections import Counter
from itertools import combinations

from . import austin, austin_cns, austin_print

SOURCES = {
    "print": austin.PDF,
    "departments": "https://registrar.utexas.edu/schedules/269/regrulesbydept",
    "math": "https://cns.utexas.edu/info-admitted-students/college-readiness/math-assessment",
    "chemistry": "https://cns.utexas.edu/info-admitted-students/college-readiness/chemistry-assessment",
    "cs": "https://www.cs.utexas.edu/undergraduate/degrees-and-programs/courses",
    "signature": "https://undergraduates.utexas.edu/academics/signature-courses/register-signature-course",
    "path": austin_cns.plans()["neuroscience"]["source"],
}
COUNTS = {"C S 312": 12, "M 408C": 33, "M 408N": 6, "CH 301": 25, "CH 104M": 150,
          "BIO 311C": 90, "UGS 302": 76, "UGS 303": 311}
CREDIT = {"C S 312": 3, "M 408C": 4, "M 408N": 4, "CH 301": 3, "CH 104M": 1,
          "BIO 311C": 3, "UGS 302": 3, "UGS 303": 3}
SIGNATURE = {
    "67380": "first_year_transfer",
    "67850": "utny_pathways",
    "67955": "tip_scholars",
    "67960": "tip_scholars",
    **{str(i): "cns_scholars" for i in (68365, 68370, 68375, 68380, 68385, 68390)},
}
# Other subject choices here are for evaluating prerequisites in isolation.
# They are not extra degree-path substitutions.
DEPENDENCIES = {
    "C S 312": (("M 408C", "M 408K", "M 408N"), "C-"),
    "CH 104M": (("CH 301", "CH 301C", "CH 301H"), "C-"),
    "BIO 311C": (("CH 301", "CH 301C", "CH 301H"), None),
}
CREDIT_GROUPS = (
    ("C S 303E", "C S 312", "C S 312H"),
    ("M 403K", "M 408C", "M 408K", "M 408N", "M 408Q", "M 408R"),
    ("CH 301", "CH 301C", "CH 301H", "CH 301N", "CH 304K"),
    ("BIO 301L", "BIO 211", "BIO 311C"),
    ("T C 302", "UGS 302", "UGS 303"),
)
GRADES = ("F", "D-", "D", "D+", "C-", "C", "C+", "B-", "B", "B+", "A-", "A")
SPECIAL = {"CH 301": (5823, "tip_discovery_authorized"), "BIO 311C": (5808, "tip")}


def options():
    """Exactly one course per sample planning slot. No new alternatives."""
    return tuple(tuple(s["codes"]) for s in austin_cns.term("neuroscience", 1)["slots"])


def notices(r):
    course, u = r["course"], r["unique"]
    if course not in COUNTS:
        raise ValueError("Outside the first-fall study")
    extra = SIGNATURE.get(u)
    if course in SPECIAL and r["group"] == SPECIAL[course][0]:
        extra = SPECIAL[course][1]
    required = []
    if course.startswith("UGS"):
        required.append("ut_first_year")
    if course == "M 408N" or extra == "cns_scholars":
        required.append("cns")
    if extra:
        required.append(extra)
    dependency = DEPENDENCIES.get(course)
    return dict(required_flags=required, special=extra,
                prior_or_concurrent=list(dependency[0]) if dependency else [],
                minimum_grade_if_prior=dependency[1] if dependency else None,
                math_placement=course in ("M 408C", "M 408N"), chemistry_assessment=course == "CH 301",
                quizzes_or_midterms_tba=course in ("CH 301", "CH 104M"),
                additional_attendance_as_assigned=course.startswith("UGS"),
                special_campus_review=extra == "utny_pathways",
                protected_room_rotation=course == "CH 104M", open_status=None, available_seats=None)


def conflicts(r):
    """Internal intersections by candidate date and unshortened printed interval."""
    for a, b in combinations(r["meetings"], 2):
        if not (a["start"] and b["start"]):
            continue
        first, end = max(a["start"], b["start"]), min(a["end"], b["end"])
        if first >= end:
            continue
        days = sorted(set(a.get("candidate_dates", a["dates"]) or ())
                      & set(b.get("candidate_dates", b["dates"]) or ()))
        if days:
            yield dict(first=a["index"], second=b["index"], start=first, end=end, dates=days)


def sections(rows):
    """Annotate, retaining all 703 unique numbers including blocked and incomplete rows."""
    result = []
    for r in rows:
        c = r["course"]
        if c not in COUNTS:
            continue
        if CREDIT[c] != r["units"]:
            raise ValueError("Changed credit")
        result.append(dict(r, notice=notices(r), internal_overlap=list(conflicts(r)),
                           missing_locations=[m["index"] for m in r["meetings"] if not m["room"]]))
    if Counter(r["course"] for r in result) != COUNTS or len({r["unique"] for r in result}) != len(result):
        raise ValueError("Input must contain the full eight-course projection")
    return result


def _meets(grade, limit):
    if limit is None:
        return grade == "CR" or (grade in GRADES and grade != "F")
    return grade in GRADES and GRADES.index(grade) >= GRADES.index(limit)


def screen(r, *, taking, flags, prior=None, current_utma=None, chemistry=None):
    """Conditional checks for a hypothetical *first UT year* and supplied credit ledger.

    `taking` represents actual concurrent codes in that scenario, not mere options.
    `current_utma` is a valid score for the semester. Missing flags remain unknown.
    `chemistry` is passed, modules_complete, modules_pending or None.
    """
    if any(type(v) is not bool for v in flags.values()):
        raise ValueError("Supply booleans or omit unknown flags")
    if current_utma is not None and (type(current_utma) is not int or not 0 <= current_utma <= 100):
        raise ValueError("Expected an active numeric assessment result")
    if chemistry not in (None, "passed", "modules_complete", "modules_pending"):
        raise ValueError("Unrecognized chemistry readiness result")
    course, deps = r["course"], notices(r)
    taking, prior = set(taking), dict(prior or {})
    if course not in taking or any(g not in (*GRADES, "CR") for g in prior.values()):
        raise ValueError("Inconsistent concurrent or earned-course inputs")
    failed, review = [], []
    for key in deps["required_flags"]:
        if not flags.get(key):
            (failed if key in flags else review).append(key)
    if deps["math_placement"]:
        prior_b = _meets(prior.get("M 305G"), "B-")
        if current_utma is None or current_utma < 70:
            if prior_b:
                # Registrar's alternative vs CNS first-year assessment instructions.
                review.append("math_assessment_and_prior_grade_review")
            else:
                (review if current_utma is None else failed).append("math_placement")
    if deps["chemistry_assessment"]:
        if chemistry is None:
            review.append("chemistry_readiness")
        elif chemistry == "modules_pending":
            failed.append("chemistry_modules_incomplete")
    if deps["prior_or_concurrent"]:
        others = deps["prior_or_concurrent"]
        if not any(c in taking or _meets(prior.get(c), deps["minimum_grade_if_prior"]) for c in others):
            if deps["minimum_grade_if_prior"] and any(prior.get(c) == "CR" for c in others):
                review.append("ungraded_transfer")
            else:
                failed.append("prior_or_concurrent")
    earned = {c for c, g in prior.items() if _meets(g, None)}
    if any(course in g and (set(g) - {course}) & (taking | earned) for g in CREDIT_GROUPS):
        failed.append("duplicate_credit")
    if course == "C S 312":
        if {"C S 314", "C S 314H"} & earned:
            failed.append("cannot_earn_after_314")
        if _meets(prior.get(course), "C-"):
            failed.append("cs_repeat")
        elif prior.get(course) == "CR":
            review.append("ungraded_repeat")
    if course == "CH 104M" and {"CH 204", "CH 317"} & (taking | earned):
        review.append("alternative_laboratory_sequence")
    if course == "BIO 311C" and "BIO 212" in (taking | earned):
        failed.append("biology_duplicate")
    if list(conflicts(r)):
        failed.append("internal_time_overlap")
    return dict(unique=r["unique"], course=course, failed=failed, review=review, eligibility=None,
                status="blocked" if failed else "review" if review else "conditional_clear")


def verify_notes(doc):
    """Compare structural claims with the exact P82 print edition, no copied prose output."""
    ids = set()
    for record in austin_print._groups(doc):
        course, unique = record["course"], record["unique"]
        if course not in COUNTS:
            continue
        note = record["note"]
        literal = " ".join(record["segments"])
        flags = notices(record)
        if not all(x in literal for x in {
            "C S 312": ("C-", "registration", "408C", "408K", "408N"),
            "BIO 311C": ("registration", "301C", "301H"),
            "CH 104M": ("C-", "registration", "301C", "301H"),
            "M 408C": ("305G", "B-"), "M 408N": ("305G", "B-"),
        }.get(course, ())):
            raise ValueError("Recheck prerequisites")
        if course == "CH 301" and "placement" not in note:
            raise ValueError("Missing assessment notice")
        if course.startswith("UGS") and ("Restricted to first-year students" not in note
                                        or "University lectures or performances" not in note):
            raise ValueError("Missing signature course rule")
        if note.count("Restricted to") != int(course.startswith("UGS") or course == "M 408N") + int(bool(flags["special"])):
            raise ValueError("Unrecognized restriction")
        for flag in flags["required_flags"]:
            tokens = {
                "cns": ("College of Natural Sciences",), "ut_first_year": ("first-year students",),
                "first_year_transfer": ("first-year transfer",), "tip": ("Texas Interdisciplinary Plan",),
                "tip_scholars": ("Texas Interdisciplinary Plan", "TIP"),
                "tip_discovery_authorized": ("Texas Interdisciplinary Plan", "Discovery Scholars"),
                "cns_scholars": ("Dean's Scholars", "Health", "Polymathic Scholars"),
                "utny_pathways": ("UTNY Pathways",),
            }
            if not all(s in note for s in tokens[flag]):
                raise ValueError("Missing cohort evidence")
        ids.add(unique)
    if len(ids) != 703:
        raise ValueError("Missing numbers")
    return len(ids)


def statistics(rows):
    items = sections(rows)
    return dict(unique_numbers=len(items), components=sum(len(s["meetings"]) for s in items),
                course_counts=dict(Counter(r["course"] for r in items)),
                extra_cohorts=dict(Counter(r["notice"]["special"] for r in items if r["notice"]["special"])),
                missing_location_numbers=sum(bool(r["missing_locations"]) for r in items),
                internally_overlapping=[r["unique"] for r in items if r["internal_overlap"]],
                live_seats=None, confirmed_eligibility=None)


def summary():
    return dict(unique_numbers=703, components=1158, course_counts=COUNTS,
                extra_cohorts=dict(tip=8, tip_discovery_authorized=16, cns_scholars=6,
                                   tip_scholars=2, utny_pathways=1, first_year_transfer=1),
                missing_location_numbers=12, internally_overlapping=["51725"],
                live_seats=None, confirmed_eligibility=None)


def progress_rows():
    yield dict(school_id="utexas.edu", term="2026-fall", scenario_id="ut_neuroscience_cs_registration",
               run_id="austin-neuro-p86-20261226", evidence_type="real_partial",
               artifact_path="university/policies/AUSTIN_NEURO.md", status="reference_only",
               blocker="live_status_cohort_permissions_qualifying_records_and_exam_assignments_unknown",
               coverage=summary())


if __name__ == "__main__":
    import argparse
    import json
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf")
    parser.add_argument("--projection")
    args = parser.parse_args()
    if args.pdf:
        with austin_print.open_print(args.pdf) as document:
            verify_notes(document)
    result = statistics(austin.sections(args.projection)) if args.projection else summary()
    if result != summary():
        raise ValueError("Neuroscience snapshot changed")
    print(json.dumps(result, indent=2))
