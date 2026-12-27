"""Independent arithmetic, section linkage and load distribution checks."""
from __future__ import annotations

from collections import Counter
from itertools import product
from math import comb, factorial, prod

from ...verify import require


def audit_changes(inputs, totals, rows, classify):
    """Reconstruct the ACC/BCOM pairs without consuming the generator's link dictionary."""
    expected = {(str(i),f"{i+shift:03}") for i in range(1,10) for shift in (0,9)}
    require(set(inputs.pairs) == expected, "ACC and BCOM key mismatch")
    counts = Counter()
    for (a,b),new_a,new_b,kind in product(expected,range(1,10),range(1,19),("bcom_only","acc_involved")):
        target = str(new_a),f"{new_b:03}"
        if (new_b-1)%9+1 != new_a:
            key = "unlisted_link"
        elif b == target[1]:
            key = "unchanged"
        elif a != target[0]:
            key = "both_request"
        else:
            key = "bcom_only_request" if kind == "bcom_only" else "acc_still_affected"
        require(classify(inputs.pairs,(a,b),target,kind) == key, "Wrong transition")
        counts[key] += 1
    require(totals["transition_categories"] == dict(counts) and
            totals["hypothetical_transitions"] == counts.total() == 5832, "Transition inventory")
    require(len(rows) == 36 and {(r["acc_300"],r["bcom_250"],r["conflict"]) for r in rows}
            == {(a,b,x) for a,b in expected for x in ("bcom_only","acc_involved")}, "Missing initial condition")
    for r in rows:
        other = next(b for a,b in expected if a == r["acc_300"] and b != r["bcom_250"])
        single = r["conflict"] == "bcom_only"
        require(r["single_requests"] == int(single) and r["paired_requests"] == 16
                and r["alternate_bcom"] == (other if single else None)
                and r["section_change_lower_bound"] == 2-int(single), "Bad change bound")
        require(all(r[x] is None for x in ("available_seats","actual_swap","remaining_time_conflicts","pass_95")),
                "No actual offer in this sample")
    require(all(totals[x] is None for x in ("seats","approved_moves","actual_disruptions","actual_recovery","pass_95")),
            "No individual outcomes")


def _histogram(fixed, early, abroad):
    """Distribute three equal 3-credit courses by multiplicity, then the 1.5-credit course."""
    weights = Counter()
    terms = [i for i in range(5) if not (i == 3 and abroad)]
    for bins in product(range(4),repeat=len(terms)):
        if sum(bins) != 3:
            continue
        ways = factorial(3) // prod(factorial(n) for n in bins)
        for small in terms:
            if bins[0] + (small == 0) > int(early):
                continue
            peak = max(2*fixed[t] + 6*n + 3*(small == t) for n,t in zip(bins,terms,strict=True))
            weights[str(peak/2)] += ways
    require(weights.total() == (len(terms)-1)**4 + int(early)*comb(4,1)*(len(terms)-1)**3,
            "Count disagrees with formula")
    return dict(weights)


def audit_plans(editions, contrast, grade_rows):
    require([r["direct_entry"] for r in editions] == [2023,2024,2025,2026], "Missing bulletin")
    require(contrast == dict(overview_named_sum=29.5, bulletin_named_sum=32.5,
            missing_from_overview_table=["ACC 301"], overview_heading=35.5, additional_mention="BA 400",
            permission_to_substitute=None), "Overview was silently reconciled")
    for i,r in enumerate(editions):
        expected = [1,2.5,10,4.5,10.5,0,3,0] if i == 0 else [3,4.5,7,4.5,10.5,0,3,0]
        terms = r["term_credits_excluding_provisional_and_capstone"]
        require([terms[f"{n}{s}"] for n in range(1,5) for s in "FW"] == expected
                and sum(expected) == r["named_fixed_credits"] and r["floating_credits"] == 10.5,
                "Fixed or floating credit total")
        require(bool(r["provisional"]) == (i < 2) and r["capstone_credits"] is None, "Provisional load")
        require((r["winter_2027_exchange_sensitivity"] is not None) == (i == 1), "Exchange scope")
        for away in ([False, True] if i == 1 else [False]):
            section = r["winter_2027_exchange_sensitivity"] if away else r["position_projection"]
            hist = _histogram(expected[2:7],i > 0,away)
            require(section["max_listed_core_credits_histogram"] == hist and
                    section["windows_only"] == sum(hist.values()), "Load projection differs")
            require(section["over_ordinary_limit_from_core_alone"] == (5 if i == 3 else None) and
                    section["petition_level_from_core_alone"] == (1 if i == 3 else None), "Credit review threshold")
            require(section["observed_student_load"] is None and section["timetable_feasibility"] is None,
                    "Core credits are not complete student loads")
    require(len(grade_rows) == 12 and Counter(r["program_year"] for r in grade_rows) == {1:3,2:4,3:4,4:1},
            "Missing year or shifted course")
    for r in grade_rows:
        require(r["program_year"]+r["example_entry"] == 2027 and r["printed_credits"] == r["catalog_hours"]
                and r["catalog_term_labels"] == ("W27(A)" if r["course"] == "STRATEGY 290" else r["term"]),
                "Offering label or credits differ")
        require(all(r[k] is None for k in ("actual_eligible_students","available_seats","meeting_times")),
                "No section inventory was observed")
