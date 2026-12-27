"""Academic-year evidence and grade-specific calendar projections for direct admits."""
from __future__ import annotations

from collections import Counter
from itertools import product

from ...verify import require
from . import evidence, prerequisites


def parse_fixed(sequence, year):
    out = []
    for code, entries in sequence.items():
        for item in entries[f"edition_{year}"].split():
            position, value = item.split(":")
            require(position in evidence.TERMS, "Unknown regular semester")
            tagged = value.endswith("?")
            credit = None if value == "varies" else float(value.removesuffix("?"))
            require((credit is None) == (code == "CAPSTONE") and tagged == (code == "BA 400"),
                    "Unknown or provisional credits mixed with printed courses")
            out.append(dict(position=position, course=code, credits=credit, tentative=tagged))
    return out


def floating_assignments(edition, courses, *, junior_winter_abroad=False):
    """Enumerate positions only. No section, attendance, elective or seat assumption."""
    require(type(junior_winter_abroad) is bool, "Specify a boolean for junior exchange")
    if junior_winter_abroad:
        require(edition["example_entry"] == 2024, "Only the Class of 2028 registration page is used for exchange")
    first = evidence.TERMS.index(edition["first_float"])
    terms = evidence.TERMS[first:-1]
    if junior_winter_abroad:
        terms = tuple(t for t in terms if t != "3W")
    for values in product(terms,repeat=len(courses)):
        if values.count("2F") <= edition["fall_two_float_limit"]:
            yield dict(zip(courses,values,strict=True))


def _core_projection(edition, positions, floats, limits, *, abroad=False):
    fixed = Counter()
    for row in positions:
        if row["credits"] is not None and not row["tentative"]:
            fixed[row["position"]] += row["credits"]
    peaks = Counter()
    for assignment in floating_assignments(edition, floats, junior_winter_abroad=abroad):
        credit = fixed.copy()
        for code,term in assignment.items():
            credit[term] += floats[code]
        peaks[max(credit.values())] += 1
    current = edition["example_entry"] == 2026
    return dict(windows_only=peaks.total(),
                max_listed_core_credits_histogram={str(k):v for k,v in sorted(peaks.items())},
                over_ordinary_limit_from_core_alone=(sum(n for x,n in peaks.items()
                    if x > limits["ordinary_term_max"]) if current else None),
                petition_level_from_core_alone=(sum(n for x,n in peaks.items()
                    if x >= limits["committee_petition_from"]) if current else None),
                observed_student_load=None, timetable_feasibility=None)


def review(inputs):
    sources, listings = inputs.sources, inputs.listings
    floats = {k:float(v["credit_hours"]) for k,v in listings.items() if v["scope"] == "floating"}
    fixed = {k:float(v["credit_hours"]) for k,v in listings.items() if v["scope"] == "fixed"}
    require({v["prerequisite_group"] for v in listings.values()} == set(prerequisites.RULES),
            "Prerequisite groups not covered")
    summaries, grade_rows = [], []
    for edition in sources["direct_entry"]:
        entry = edition["example_entry"]
        lines = parse_fixed(inputs.sequence,entry)
        eligible = [r for r in lines if not r["tentative"] and r["credits"] is not None]
        provisional = [r for r in lines if r["tentative"]]
        require([r["course"] for r in provisional] == ([edition["provisional_senior_winter"]]
                if edition["provisional_senior_winter"] else []), "Provisional status changed")
        require({r["course"] for r in eligible} == set(fixed), "Fixed number inventory differs")
        if entry == 2026:
            require({r["course"]:r["credits"] for r in eligible} == fixed, "Course and 2026 credit values differ")
        schedule = {}
        for t in evidence.TERMS:
            term = [r for r in eligible if r["position"] == t]
            schedule[t] = sum(r["credits"] for r in term)
            if entry + int(t[0]) - 1 != 2026:
                continue
            for item in term:
                listing = listings[item["course"]]
                token = "F26" if t.endswith("F") else "W27"
                observed = [x for x in listing["offered"].split() if x.startswith(token)]
                grade_rows.append(dict(example_entry=entry,program_year=int(t[0]),term=token,
                                       course=item["course"],printed_credits=item["credits"],
                                       catalog_term_labels=" ".join(observed),catalog_hours=float(listing["credit_hours"]),
                                       actual_eligible_students=None,available_seats=None,meeting_times=None))
        summaries.append(dict(bulletin=edition["edition"], direct_entry=entry,
                              business_minimum=edition["business_minimum"],
                              remaining_either_category=edition["degree_minimum"] - edition["nonbusiness_minimum"]
                              - edition["business_minimum"],
                              term_credits_excluding_provisional_and_capstone=schedule,
                              named_fixed_credits=sum(schedule.values()), floating_credits=sum(floats.values()),
                              provisional=provisional, capstone_credits=None,
                              position_projection=_core_projection(edition,lines,floats,sources["limits_2026"]),
                              winter_2027_exchange_sensitivity=(_core_projection(edition,lines,floats,
                                  sources["limits_2026"],abroad=True) if entry == 2024 else None)))
    overview = sources["overview"]
    older = set(overview["listed_fixed_course_numbers"])
    omissions = sorted(set(fixed) - older)
    contrast = dict(overview_named_sum=sum(fixed[k] for k in older), bulletin_named_sum=sum(fixed.values()),
                    missing_from_overview_table=omissions, overview_heading=overview["fixed_credits"],
                    additional_mention=overview["also_mentions"], permission_to_substitute=None)
    grade_rows.sort(key=lambda r:(r["program_year"],r["term"],r["course"]))
    return summaries, contrast, grade_rows
