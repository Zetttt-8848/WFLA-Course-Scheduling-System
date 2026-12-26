"""Finite variations on public academic examples, with no student or site assignments."""
from __future__ import annotations

from copy import deepcopy
from itertools import combinations, product

from ...verify import require
from . import source

CONDITIONAL = ("development", "exceptional_learner")


def _condition(slot):
    if "if_not_already_completed" not in slot["flags"]:
        return None
    return "exceptional_learner" if slot["codes"] == ["EDIS 3020"] else "development"


def teaching_options(template, *, entry_year=3, still_due=CONDITIONAL):
    """Retain a single teaching field across all six secondary methods / seminar / internship groups.

    Only explicitly semester-flexible positions move. When admission is in year 2 the first term of
    the major is recorded separately because the season is not specified.
    """
    require(entry_year in (2, 3), "review entry year")
    due = frozenset(still_due)
    require(due <= set(CONDITIONAL), "unknown condition")
    tracks = source.TRACKS if template["key"] == "secondary" else (None,)
    for track in tracks:
        variables, domains = [], []
        earlier = []
        terms = [{**t, "items": []} for t in template["terms"]]
        for t in template["terms"]:
            for cell in t["items"]:
                if cell["track"] and cell["track"] != track:
                    continue
                if entry_year == 2 and "earlier_if_second_year_entry" in cell["flags"]:
                    earlier.append({**cell, "year": 2, "when": "first_major_term", "season": None})
                    continue
                if (condition := _condition(cell)) and condition not in due:
                    continue
                variables.append((t, cell))
                domains.append(list(product(cell["season_options"] or [t["season"]], cell["codes"])))
        for choice in product(*domains):
            options = deepcopy(terms)
            groups = {(o["year"], o["season"]): o for o in options}
            for (period, slot), (season, code) in zip(variables, choice, strict=True):
                target = groups[period["year"], season]
                target["items"].append({**deepcopy(slot), "selected": code, "source_season": period["season"]})
            yield {"key": template["key"], "entry_year": entry_year, "still_due": sorted(due),
                   "field": track, "terms": options, "earlier": deepcopy(earlier),
                   "conditions": deepcopy(template["conditions"])}


def check_window(plan, *, extra_final_courses=0, abroad=()):
    """Screen only two published exclusions, leaving field site logistics unverified."""
    require(type(extra_final_courses) is int and extra_final_courses >= 0, "course count")
    require(plan["key"] in source.TEACHING, "not a teacher preparation program")
    out = []
    if extra_final_courses and not plan["conditions"]["spring_site"]["additional_coursework_allowed"]:
        out.append("final_semester_no_extra_courses")
    if any(year in {3, 4} and term in {"fall", "spring"} for year, term in abroad):
        out.append("school_based_term_study_abroad")
    return out


def allowed_day_sets(plan, days):
    """Hypothetical field-site days, limited to the supplied calendar. No official weekdays."""
    labels = tuple(days)
    require(labels and len(labels) <= 7 and len(set(labels)) == len(labels), "distinct calendar days")
    yield from combinations(labels, plan["conditions"]["fall_site"]["days_per_week"])


def speech_core_variants(guide):
    """Use the printed recommendation windows. The seven core labels are a partial timetable."""
    options = [p["transfer_semesters"] for p in guide["core"]]
    requirement = guide["prior"]
    for indices in product(*options):
        periods = {p["code"]: index for p, index in zip(guide["core"], indices, strict=True)}
        require(len(periods) == len(indices), "duplicate core label")
        if not all(periods[label] < periods[requirement["course"]] for label in requirement["requires_all"]):
            continue
        semesters = []
        for k in range(1, 5):
            core = [v for v in guide["core"] if periods[v["code"]] == k]
            credits = sum(v["units"] for v in core)
            semesters.append({"transfer_semester": k, "season": guide["seasons"][k-1],
                              "core_labels": [v["code"] for v in core],
                              "core_units": credits,
                              "unfilled_to_minimum_from_core_alone": max(0, guide["minimum_each_term"]-credits)})
        yield semesters
