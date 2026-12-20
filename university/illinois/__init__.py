"""UIUC public course panel and simulated requests, Fall 2026."""
from __future__ import annotations

from collections import Counter
from copy import deepcopy

from ..campus.protocol import digest
from ..campus.schema import validate
from .cohort import SCHOOL, TERM, inputs, read, simulate
from .supply import compile_supply


STUDY = read("preregistration.json")
SCENARIOS = tuple(STUDY["scenarios"])


def component_bounds(students, supply):
    """Necessary conditions only. A single section's placements cannot add seats."""
    n = len(students)
    required = Counter(r["courses"][0] for p in students for r in p["requests"]
                       if len(r["courses"]) == 1)
    seats = Counter()
    for s in supply["sections"]:
        seats[s["course"], s["component"]] += max(o["capacity"] for o in s["options"])
    rows = [{"course": c, "component": k, "forced_requests": required[c],
             "assumed_seats": limit, "shortfall": max(0, required[c] - limit)}
            for (c, k), limit in sorted(seats.items())]
    return {"by_component": rows, "upper_bound_complete": n - max(x["shortfall"] for x in rows)}


def build(scenario="base"):
    """Rebuild one JSON-safe campus-1 instance without any network or solver call."""
    if scenario not in SCENARIOS:
        raise ValueError(f"Unknown Illinois scenario {scenario!r}")
    parameters = deepcopy(STUDY["scenarios"][scenario])
    weights, programs, rules, enrollment, source_hash = inputs()
    students, trace = simulate(weights, programs, rules, parameters)
    used = {c for p in students for r in p["requests"] for c in r["courses"]}
    if not parameters["demo"] and used != set(rules):
        raise ValueError("Unexpected change in the course panel")
    supply, scope = compile_supply({c: rules[c] for c in sorted(used)}, parameters)
    evidence = {
        "study_id": STUDY["id"], "scenario": scenario, "study_hash": digest(STUDY),
        "curriculum_margin_rule_hash": source_hash, "enrollment": enrollment,
        "sample_sequences": trace, "supply": scope,
        "model_bounds": component_bounds(students, supply),
        "sample_credit_hours": sum(t["sample_hours"] * t["simulated_records"] for t in trace),
        "included_credit_hours": sum(p["min_credits"] for p in students),
        "request_groups": sum(len(p["requests"]) for p in students),
        "actual_requests": None, "actual_teaching_capacity": None, "actual_pass_95": None,
    }
    doc = {
        "schema": "campus-1", "school_id": SCHOOL, "term": TERM,
        "scenario_id": f"{STUDY['id']}.{scenario}", "evidence_type": "public_simulation",
        "population": {"confirmed": False, "enrolled_count": None,
                       "synthetic_count": len(students)},
        "students": students, **supply, "evidence": evidence,
        "assumptions": {
            **parameters, "population_unit": "one synthetic person per simulated registration",
            "year": "sample term 3 treated as sophomore fall for every program",
            "eligibility": "selected prerequisite branches already passed, no extra restrictions",
            "preferences": "first retained option per sample row, otherwise none",
            "staffing": "one independent post per section, 4000 minute cap, listed options only",
            "section_seats": "floor(room inventory * seat_fraction) available to the panel",
            "opening": "all selected sections offered, all can keep their published placements",
            "travel_minutes": "constant across buildings, zero within one building",
            "intensity": "one per contact minute, other work unknown",
            "outside_panel": "no other student obligations or unobserved room blocks modeled",
            "alternative_time": "same-room policy example, simulated permission only",
        },
    }
    validate(doc)
    return doc
