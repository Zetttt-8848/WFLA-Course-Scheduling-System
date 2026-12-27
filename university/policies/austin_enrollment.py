"""P100. Fall 2026 UT printed class formats, stated cohort sizes and access gates.

Design descriptions and syllabus expectations never become registration limits.
"""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import re

from . import austin, austin_neuro, austin_print, austin_revisions

MANIFEST = Path(__file__).with_name("austin_formats.json")
FORMAT = {"up_to_35": "35 or fewer", "at_least_100": "100 or more"}
CODES = ("UGS 302", "UGS 303")
SIGNATURE = "https://undergraduates.utexas.edu/academics/signature-courses/"
SOURCE = {
    "print": austin.SOURCE,
    "registration": SIGNATURE+"register-signature-course",
    "description": SIGNATURE+"about-signature-courses",
    "status": "https://registrar.utexas.edu/schedules/status",
    "current": "https://registrar.utexas.edu/schedules/269/using",
}
# (document, page, observed numbers, stated whole-class count, qualification, digest)
STATED = (
    ("17373436", 3, ("69070", "69075", "69080", "69085", "69090", "69095"), 100, "expected",
     "1cc68d848ed830bee741ab977a21fcc14f3d15b70cbc1d15b82a7a7b62a24f55"),
    ("17370884", 2, ("69000", "69005"), 50, "syllabus_count",
     "c5d6c0136ca7870c6cf99b77df36afa6004d0819d0a501eb949a898ab633339f"),
    ("17375408", 6, ("68572", "68573", "68574"), 50, "approximate",
     "08e2fc6f4ced391bdc1e2a57d685c4a551be1fde97f564c9a9dc43d7063bbbc3"),
)


def groups(doc):
    """Rebuild from a local copy opened via austin_print.open_print."""
    seen = {}
    for r in austin_print._groups(doc):
        rank, _ = austin.rank_units(r["course"], r["division"])
        if rank not in ("lower", "upper"):
            continue
        matches = [k for k, text in FORMAT.items()
                   if re.search(r"Designed to accommodate "+text+r" students\b", r["note"])]
        if len(matches) > 1:
            raise ValueError("Conflicting class-format statements")
        label = matches[0] if matches else None
        if seen.setdefault(r["group"], label) != label:
            raise ValueError("Inconsistent printed group")
    return {k: sorted(g for g, v in seen.items() if v == k) for k in FORMAT}


def _labels():
    meta = json.loads(MANIFEST.read_text(encoding="utf8"))
    data = meta["groups"]
    labels = {g: k for k in FORMAT for g in data[k]}
    key = json.dumps(data, separators=(",", ":"), sort_keys=True).encode("ascii")
    if (meta["source_sha256"] != austin.DIGEST or len(labels) != 610
            or sha256(key).hexdigest() != "643360e8678914c31d60080a2069ad26da8629aef6d992e3f2e80143e19e3c43"):
        raise ValueError("Review format edition")
    return labels


def _unknown():
    return dict(initial_limit=None, closing_limit=None, reserved_count=None, seats_taken=None,
                remaining=None, observed_status=None)


def formats(rows):
    """One row per undergraduate registration number. Group descriptions may be shared."""
    labels = _labels()
    for r in rows:
        if r["rank"] not in ("lower", "upper"):
            continue
        course = r["course"]
        yield dict(unique=r["unique"], course=course, group=r["group"], page=r["header_page"],
                   format_description=labels.get(r["group"]), source=SOURCE["print"],
                   # Program-wide teaching format only. No adjustment to section limits.
                   signature_seminar_typical=18 if course == "UGS 302" else None,
                   signature_lecture_range=[50, 250] if course == "UGS 303" else None,
                   signature_discussion_typical=17 if course == "UGS 303" else None,
                   signature_source=SOURCE["description"] if course in CODES else None, **_unknown())


def stated():
    """One row per document, not a quantity to repeat for every registration number."""
    for doc, page, group, count, kind, digest in STATED:
        yield dict(course="UGS 303", numbers=list(group), stated_total=count, basis=kind,
                   discussion_range=[16, 17] if doc == "17373436" else None,
                   source=austin_revisions.ROOT+doc+"/", page=page, sha256=digest,
                   indexed_only=doc == "17375408", **_unknown())


def discussion_scenarios():
    """Conditional on exactly 100 distributed across the six named discussions."""
    group = STATED[0][2]
    for smaller in combinations(group, 2):
        yield {u: (16 if u in smaller else 17) for u in group}


def signature_gate(row, *, population, period, status=None, advisor_reserved=None,
                   in_access_period=None, attending_orientation=None):
    """Screen one standard fall registration attempt. No self-service guarantee.

    Population is assessed when taking the class (two completed long semesters
    implies continuing). For continuing transfers, use continuing only for the
    ordinary route. Transfer-only arrangements require separate confirmation.
    """
    if row["course"] not in CODES:
        raise ValueError("Expected UGS 302 or UGS 303")
    if population not in ("first_year", "new_transfer", "continuing", "continuing_transfer"):
        raise ValueError("Unrecognized student category")
    if period not in ("april", "summer", "other"):
        raise ValueError("Unrecognized period")
    if status not in (None, "open", "open_reserved", "closed", "canceled", "waitlisted", "waitlisted_reserved"):
        raise ValueError("Unrecognized status")
    if any(v is not None and type(v) is not bool
           for v in (advisor_reserved, in_access_period, attending_orientation)):
        raise ValueError("Boolean or unknown required")
    hard, review = [], []
    continuing = population.startswith("continuing")
    special = austin_neuro.notices(row)["special"]
    # P86 remains authoritative for other restrictions and prerequisites.
    if special == "first_year_transfer" and population != "new_transfer":
        hard.append("restricted_to_first_year_transfers")
    elif special and special != "first_year_transfer":
        review.append("retain_program_gate:"+special)
    if status is None:
        review.append("registration_status_unknown")
    elif status in ("closed", "canceled"):
        hard.append(status)
    elif status.startswith("waitlisted"):
        hard.append("no_signature_waitlist")
        review.append("status_inconsistent_with_program_rule")
    if in_access_period is not True:
        (hard if in_access_period is False else review).append("registration_window")
    if period == "summer":
        if continuing:
            hard.append("summer_new_students_only")
        elif attending_orientation is not True:
            (hard if attending_orientation is False else review).append("summer_orientation")
    if continuing:
        if row["course"] == "UGS 302":
            hard.append("continuing_no_302")
        if status == "open_reserved":
            hard.append("continuing_no_reserved")
        if period == "other":
            review.append("outside_documented_april_route")
        review.append("program_office_exception_to_printed_first_year_rule")
        if population == "continuing_transfer":
            review.append("separate_transfer_only_route_not_assessed")
    elif status == "open_reserved" and advisor_reserved is not True:
        (hard if advisor_reserved is False else review).append("advisor_eligibility")
    return dict(unique=row["unique"], supplied_status=status, hard=hard, review=review,
                route="blocked" if hard else "review" if review else "request_only",
                office_open_303_choices=3 if continuing and row["course"] == "UGS 303" else None,
                source=SOURCE["registration"], waitlist=False, **_unknown())


def verify(rows, docs):
    rows = list(rows)
    candidates = austin_neuro.sections(rows)
    by_id = {r["unique"]: r for r in rows}
    links = {r["unique"]: r for r in docs}
    for entry in stated():
        for u in entry["numbers"]:
            h = links.get(u)
            if (not h or h["term"] != "2026-fall" or h["course"] != entry["course"]
                    or h["url"] != entry["source"]):
                raise ValueError("Stated-size source mismatch")
            if ((u not in by_id) != entry["indexed_only"]
                    or u in by_id and by_id[u]["course"] != entry["course"]):
                raise ValueError("Review printed/indexed match")
    if len({by_id[u]["group"] for u in STATED[0][2]}) != 1:
        raise ValueError("Not a common cohort")
    all_rows = list(formats(rows))
    all_counts = Counter(e["format_description"] for e in all_rows)
    sub_counts = Counter(e["format_description"] for e in formats(candidates))
    if (len({e["unique"] for e in all_rows}) != 7806
            or all_counts != {"up_to_35": 848, "at_least_100": 1069, None: 5889}
            or sub_counts != {"up_to_35": 6, "at_least_100": 201, None: 496}):
        raise ValueError("Review class format coverage")
    return True


def summary():
    return dict(ug_numbers=7806, ug_labeled_numbers=1917, ug_labeled_groups=len(_labels()),
                neuro_candidates=703, neuro_labeled_numbers=207, signature_numbers=387,
                stated_cohorts=3, print_intersection=8, index_only=3, initial_limits=0,
                public_remaining_seat_counts=0, public_reserved_counts=0)


def progress_rows():
    yield dict(school_id="utexas.edu", term="2026-fall", scenario_id="ut_format_and_access",
               run_id="austin-enrollment-p100-20261226", evidence_type="real_partial",
               artifact_path="university/policies/AUSTIN_ENROLLMENT.md", status="reference_only",
               blocker="design_descriptions_not_closing_limits_status_and_seats_unknown",
               coverage=summary())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--verify-pdf", help="Official P82 print PDF for optional recomputation")
    args = parser.parse_args()
    if args.verify_pdf:
        with austin_print.open_print(args.verify_pdf) as pdf:
            if groups(pdf) != json.loads(MANIFEST.read_text(encoding="utf8"))["groups"]:
                raise ValueError("Class formats differ")
    print(json.dumps(summary(), indent=2))
