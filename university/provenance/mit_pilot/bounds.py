"""Set identification for the Fall 2014 MIT CI-H/HW pilot.

The common population here means students who joined at least one waitlist.
The number of selector users, enrollments and survey respondents is unknown.
"""

from __future__ import annotations

from math import lcm
from pathlib import Path

from ...campus.protocol import digest
from ..registry import _decoded

HERE = Path(__file__).resolve().parent
FROZEN = "28f07d306c7b064128c2786fde35824b37eb6caae77dc4d4165e514d21701092"
MODES = ("exact", "nearest", "truncate")


def load():
    data = _decoded(HERE / "observations.json")
    if digest(data) != FROZEN:
        raise ValueError("Source values or denominators changed")
    return data


def counts(p, n, mode):
    """Permitted integer counts for the reported integer percentage p out of n.

    Closed half-point bands cover either rule at a tie. Truncation has a strict
    upper endpoint. For an empty interval the lower bound exceeds the upper.
    """
    if (type(p) is not int or not 0 <= p <= 100 or type(n) is not int or n <= 0
            or mode not in MODES):
        raise ValueError("Invalid percentage, denominator or rounding method")
    low = max(0, 2 * p - (mode == "nearest"))
    high = min(200, 2 * p + (mode == "nearest") + 2 * (mode == "truncate"))
    subtract = int(mode == "truncate" and p < 100)
    return ((low * n + 199) // 200, (high * n - subtract) // 200)


def conditional(n, rates, mode):
    """Tight marginal ranges at a *hypothetical* fixed waitlisted cohort size.

    a and b are disjoint one- and two-list groups. c is the number offered.
    The overlap with multiple lists is bounded by max(0,c-a), min(c,n-a).
    """
    (amin, amax), (bmin, bmax), (cmin, cmax) = (counts(p, n, mode) for p in rates)
    if amin > amax or bmin > bmax or cmin > cmax or amin + bmin > n:
        return None
    amax = min(amax, n - bmin)
    abmax = min(n, amax + bmax)
    # To minimize list memberships, give the largest permitted mass to
    # exactly one list, then two, and put all remaining people on three.
    return {
        "waiting": (n, n),
        "three_or_more": (n - abmax, n - amin - bmin),
        "multiple_with_offer": (max(0, cmin - amax), min(cmax, n - amin)),
        "no_offer": (n - cmax, n - cmin),
        "memberships_min": (3 * n - amax - abmax, None),
    }


def identify(rates, cap, mode):
    """Optional sensitivity if all waitlisted students belong to an observed larger group."""
    if type(cap) is not int or cap < 1:
        raise ValueError("A positive integer cap is required")
    bounds, admissible = {}, 0
    for n in range(1, cap + 1):
        result = conditional(n, rates, mode)
        if result is None:
            continue
        admissible += 1
        for k, (left, right) in result.items():
            if k not in bounds:
                bounds[k] = [left, right]
            bounds[k][0] = min(left, bounds[k][0])
            if right is not None:
                bounds[k][1] = max(right, bounds[k][1])
    if not admissible:
        raise ValueError("Inconsistent cap and reported percentages")
    return {"compatible_denominators": admissible, "ranges": bounds}


def common_group_rates(rates, *, half_point_band):
    """Conservative envelopes in basis points. No headcount input.

    The arithmetic uses the observed case in which the high ends of the
    two disjoint shares sum to below 100%. Reject inputs outside that case.
    """
    if type(half_point_band) is not bool:
        raise ValueError("Boolean band switch expected")
    if len(rates) != 3 or any(type(p) is not int or not 1 <= p <= 99 for p in rates):
        raise ValueError("Expected three interior integer percentages")
    a, b, c = [100 * p for p in rates]
    d = 50 if half_point_band else 0
    if a + b + 2 * d > 10000:
        raise ValueError("Overlapping or incompatible groups")
    return {
        "multiple_lists": [10000 - a - d, 10000 - a + d],
        "three_or_more": [10000 - a - b - 2 * d, 10000 - a - b + 2 * d],
        "multiple_with_offer": [max(0, c - a - 2 * d), min(c + d, 10000 - a + d)],
        "no_offer": [10000 - c - d, 10000 - c + d],
        "min_memberships_per_10000": 30000 - 2 * a - b - 3 * d,
    }


def build():
    data = load()
    notes = data["observations"]
    values = {k: item["value"] for k, item in notes.items()}
    if any(type(v) is not int or v <= 0 for v in values.values()):
        raise ValueError("Unrecognized observed counts")
    waiting_keys = ("one", "two", "offer")
    if {k for k, r in notes.items() if r["base"] == "Waitlisted students"} != set(waiting_keys):
        raise ValueError("Cannot combine other denominators")
    rates = tuple(values[k] for k in waiting_keys)
    total = values["tools"]
    other = total - values["first_year"] - values["second_year"]
    if other < 0:
        raise ValueError("Inconsistent class years")
    modes = {mode: identify(rates, total, mode) for mode in MODES}
    # A denominator of 100 always works for these interior percentages.
    # Once a witness exists, multiplying all its cells preserves the rates.
    if total < 100 or conditional(100, rates, "exact") is None:
        raise ValueError("No scalable witness for the published rates")
    # In exact mode each reduced denominator must divide the cohort size.
    from fractions import Fraction
    divisor = lcm(*(Fraction(p, 100).denominator for p in rates))
    if modes["exact"]["compatible_denominators"] != total // divisor:
        raise ValueError("Exact denominator check failed")
    return dict(schema="mit-communication-pilot-1", school_id=data["school_id"],
                term=data["term"], checked=data["checked"], source_digest=FROZEN,
                evidence_type="real_partial", status="reference_only", phase="historical_reference",
                N=None, K=None, pass_95=None, hard_violations=None,
                distinct_pilot_users=total, other_or_unspecified_year=other,
                waitlisted_people_observed=None, schedule_population_observed=None,
                nominal=common_group_rates(rates, half_point_band=False),
                nearest_envelope=common_group_rates(rates, half_point_band=True),
                waiting_without_cap={m: [modes[m]["ranges"]["waiting"][0], None] for m in MODES},
                if_all_waitlisted_used_pilot=modes)


def progress_rows():
    result = build()
    yield dict(school_id=result["school_id"], term=result["term"], evidence_type="real_partial",
               status="reference_only", scenario_id="communication_pilot", run_id=result["schema"],
               coverage={"scope": load()["scope"], "reported_tool_users": result["distinct_pilot_users"],
                         "waitlisted_people_observed": None, "request_outcome_links": None},
               N=None, K=None, hard_violations=None, pass_95=None, affected=None, recovered=None,
               newly_unserved=None, student_load_p95=None, instructor_load_p95=None, runtime_s=None,
               blocker="limited_pilot_and_unlinked_denominators",
               artifact_path="university/provenance/mit_pilot/README.md")
