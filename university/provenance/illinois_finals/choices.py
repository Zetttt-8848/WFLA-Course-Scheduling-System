"""Count hypothetical sets of class components while preserving every request within a branch."""

from __future__ import annotations

from collections import Counter
from itertools import product
from math import prod

from ..relocations.review import NONE, require
from .calendar import DAYS, fixed_event, meeting, portfolio

MATH = ("MATH/220", "MATH/221")
SCIENCE = ("ASTR/121", "ASTR/122", "ASTR/150")
REQUIRED = ("CS/100", "CS/124", "ENG/100", "RHET/105")


def mask(row):
    """Represent occupied minutes in five-minute ticks. The reviewed clocks align exactly."""
    value = 0
    for day, (a, b) in meeting(row):
        require(a % 5 == b % 5 == 0, "Refine time grid before evaluating a new minute boundary")
        offset = (DAYS.index(day) * 1440 + a) // 5
        value |= ((1 << ((b - a) // 5)) - 1) << offset
    return value


def grouped(profiles, course):
    """Conditional scenario for a first-time Grainger CS student with standard placements."""
    raw = profiles[course]
    rows = [r for r in raw if not set(r[4].split("-")) &
            {"avoid_grainger", "external", "avoid_cs", "merit", "housing", "llc"}]
    if course in MATH + SCIENCE[:2]:
        packs = [(a, b) for a in rows for b in rows if a[0] == "lec"
                 and b[0] in ("dis", "dis_online") and a[1] == b[1]]
    elif course == "CS/124":
        packs = [(a, b) for a in rows for b in rows if a[0] == "lec_online" and b[0] == "lab"]
    elif course in REQUIRED + SCIENCE[2:]:
        packs = [(a,) for a in rows]
    else:
        raise ValueError("Review degree applicability before adding course")
    out = Counter()
    for items in packs:
        masks = tuple(map(mask, items))
        require(len(items) < 2 or not masks[0] & masks[1], "Intra-course component overlap")
        refs = [row[5] for row in items if row[5]]
        require(len(refs) <= 1, "Review duplicate primary sections")
        out[sum(masks), refs[0] if refs else ""] += prod(r[-1] for r in items)
    require(out, "Unresolved component requirement")
    return out


def conditional_branch(courses, panels, academic, joined, calculus, science):
    require(calculus in MATH and science in SCIENCE, "Unscreened course branch")
    names = REQUIRED + (calculus, science)
    options = {k: grouped(courses["profiles"], k) for k in names}
    fixed = {k: fixed_event(v, academic) for k, v in panels["windows"].items()}
    primary = joined["primary_by_lecture"]
    ordered = sorted(names, key=lambda k: len(options[k]))
    by_finals = Counter()

    def visit(i, occupied, references, count):
        if i == len(ordered):
            by_finals[references] += count
            return
        for (bits, ref), multiplicity in options[ordered[i]].items():
            if not occupied & bits:
                visit(i + 1, occupied | bits, references + ((ref,) if ref else ()), count * multiplicity)

    visit(0, 0, (), 1)
    total = prod(sum(t.values()) for t in options.values())
    results = Counter()
    for mixed, count in by_finals.items():
        require(len(mixed) == 3 and len(set(mixed)) == 3, "Expected three published primary exams")
        exams = {ref: fixed[primary[ref]] for ref in mixed}
        check = portfolio(exams)
        results["overlap"] += count * bool(check["overlap_minutes"])
        results["strict_triple"] += count * bool(check["starts_under_24h"])
        results["boundary_triple"] += count * bool(check["starts_exactly_24h"])
        results["same_day"] += count * (len({a // 1440 for a, _ in exams.values()}) < len(exams))
    return dict(calculus=calculus, science=science, requested=list(names),
                credits_enrolled=17 if calculus == MATH[0] else 16, credits_counting=16,
                before_cross_course_clock_screen=total, disjoint_class_clocks=by_finals.total(),
                clock_conflicts=total - by_finals.total(), fixed_exam_screens=dict(results),
                elective_substitution=False, complete_obligation_status="unknown")


def cases(observed):
    rows = [conditional_branch(observed["course_profiles"], observed["panels"], observed["academic"],
                               observed["joined"], a, b) for a, b in product(MATH, SCIENCE)]
    return dict(evidence_type="synthetic", status="reference_only", holdout_eligible=False,
                unit="section_combinations_in_a_hypothetical_curriculum_branch", branches=rows, **NONE)
