"""Edition-sensitive choices and timing checks for USC media sequences."""
from __future__ import annotations

from collections import defaultdict
from itertools import product, permutations

from ...verify import require
from . import grid


def policy(key):
    if key in ("comm", "comm2"):
        return {"pages": [1, 2, 3], "grouped_pick_one_per_pair": grid.GROUPS,
                "grid_description_notation": {"COMM 301": "COMM 301Lg"},
                "electives": [
                    {"units": 16, "subjects": ["COMM"], "range": [300, 499]},
                    {"units": 4, "subjects": ["COMM"], "range": [400, 499], "no_cross_listing": True,
                     "exclude": ["COMM 443", "COMM 490", "COMM 494", "COMM 499"]},
                    {"units": 4, "subjects": ["COMM", "ASCJ"], "range": [100, 499],
                     "exclude": ["ASCJ 100x", "ASCJ 220x", "COMM 205x"]}]}
    if key in ("pra", "pra26", "pra2"):
        return {"pages": [1, 2],
                "before": {"PR 351A": ["PR 209", "PR 250"], "PR 427": ["PR 351A"], "PR 429": ["PR 351A"],
                           "PR 450": ["PR 351B", "PR 427"] if key == "pra" else ["PR 427"]},
                "upper_pr_or_jour_units": 20 if key == "pra" else 16}
    if key in ("jour26", "jour2"):
        return {"pages": [1, 2, 3, 4] if key == "jour2" else [1, 2, 3],
                "before": {"JOUR 301": ["JOUR 307"], "JOUR 307": ["JOUR 207"], "JOUR 322": ["JOUR 307"],
                           "JOUR 372": ["JOUR 307"], "JOUR 414": ["JOUR 322", "JOUR 372"]},
                "co": {"JOUR 321": ["JOUR 206"], "JOUR 307": ["JOUR 206"]},
                "concurrent_note_in_grid": {"JOUR 207": "JOUR 321"} if key == "jour2" else {},
                "JOUR 206": {"units_each": 1, "required_units": 2, "both_modes": ["community", "live"],
                             "order": "either", "co_listed": ["JOUR 307", "JOUR 321"]},
                "advisory_before_321_if_selected": "ASCJ 200",
                "description_reporting_menu": {
                    "coded": {"JOUR "+n: (2 if n == "320" else 6 if n in {"402", "403"} else 4)
                              for n in "310 320 402 403 405 435 441 445 446 447 448 458 488".split()},
                    "uncoded_audio": 4},
                "upper_pr_or_jour_units_by_reporting_units": {"4": 10, "6": 8}}
    if key in grid.SCA:
        return {"pages": [1], "degree_total": 128, "major_total": 44 if key == "ba" else 64,
                "includes_transfer_credit": key == "ba", "freshmen_only": key == "bfa"}
    return {}


def term_options(plan, ordinal):
    """Return local named-course selections. Program-wide shared choices require variants()."""
    term, = (t for t in plan["terms"] if t["ordinal"] == ordinal)
    options = []
    for slot in term["items"]:
        if slot["kind"] in ("course", "one_of", "shared_choice"):
            options.append(slot["codes"])
    if not options:
        return
    for labels in product(*options):
        if len(set(labels)) < len(labels):
            continue
        if any(sum(code in pair for code in labels) > 1 for sets in grid.GROUPS.values() for pair in sets):
            continue
        yield list(labels)


def theory_assignments(pairs):
    for selected in product(*pairs):
        yield from permutations(selected)


def variants(plan):
    """Jointly enumerate the two named COMM core groups and Annenberg experience across the whole grid."""
    require(plan["key"] in {"comm", "comm2"}, "requires the revised COMM chart")
    rules = policy(plan["key"])["grouped_pick_one_per_pair"]
    places = defaultdict(list)
    for t in plan["terms"]:
        for item in t["items"]:
            if item["kind"] == "shared_choice":
                places[item["category"]].append((t["ordinal"], item["slot"]))
            elif item["kind"] == "one_of":
                places["experience"].append((t["ordinal"], item["slot"]))
    require({k: len(v) for k, v in places.items()} == {"theory": 3, "methods": 2, "experience": 1},
            "changed COMM chart")
    for theory, methods, exp in product(theory_assignments(rules["theory"]),
                                        theory_assignments(rules["methods"]), [("ASCJ 200",), ("ASCJ 210",)]):
        yield {position: label for k, labels in zip(("theory", "methods", "experience"),
                                                     (theory, methods, exp), strict=True)
               for position, label in zip(places[k], labels, strict=True)}


def audit(plan):
    k = plan["key"]
    rules = policy(k)
    terms = plan["terms"]
    actual = defaultdict(list)
    for t in terms:
        for item in t["items"]:
            if item["kind"] == "course":
                actual[item["codes"][0]].append(t["ordinal"])
    timing = []
    for relation in ("before", "co"):
        for code, required in rules.get(relation, {}).items():
            target, = actual[code]
            for label in required:
                prior = actual.get(label, [])
                satisfied = target in prior if relation == "co" else any(n < target for n in prior)
                timing.append({"course": code, "relation": relation, "needed": label, "at": target, "seen": prior,
                               "status": "present" if satisfied else ("check_timing" if prior else "not_in_grid")})
    for code, label in rules.get("concurrent_note_in_grid", {}).items():
        target, = actual[code]
        timing.append({"course": code, "relation": "co_page_one_note", "needed": label, "at": target,
                       "seen": actual[label], "status": "present" if target in actual[label] else "check_timing"})
    report = {"id": plan["id"], "timing": timing,
              "unit_checks": [t["unit_comparison"] for t in terms],
              "units_from_printed_totals": [sum(t["printed_units"][j] for t in terms) for j in (0, 1)]}
    if k in {"comm", "comm2"}:
        selections = list(variants(plan))
        enrollments = {tuple(sorted((n, value) for (n, _), value in v.items())) for v in selections}
        report["shared_choice_slot_assignments"] = len(selections)
        report["shared_choice_different_term_multisets"] = len(enrollments)
    if "upper_pr_or_jour_units" in rules or k in {"jour26", "jour2"}:
        report["pr_or_jour_grid_elective_units"] = sum(
            i["units"][0] for t in terms for i in t["items"] if i["category"] == "jp_upper")
    if k in {"jour26", "jour2"}:
        report["practicum_occurrences"] = actual["JOUR 206"]
        report["practicum_each_with_both_coreqs"] = all(
            n in actual["JOUR 321"] and n in actual["JOUR 307"] for n in actual["JOUR 206"])
        report["practicum_pairwise_cover"] = (
            sorted(actual["JOUR 206"]) == sorted(actual["JOUR 307"]+actual["JOUR 321"]))
        report["advanced_reporting"] = [
            {"reporting_units": int(n), "required_upper_units": upper,
             "grid_upper_minus_required": report["pr_or_jour_grid_elective_units"]-upper}
            for n, upper in rules["upper_pr_or_jour_units_by_reporting_units"].items()]
    return report
