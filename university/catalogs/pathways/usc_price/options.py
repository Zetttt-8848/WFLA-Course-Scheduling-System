"""Local menu arithmetic, not institutional degree audits."""
from __future__ import annotations

from collections import Counter
from itertools import combinations, product

from ...verify import require


def credit_counts(courses, targets, counts=None):
    """Exact sums, records with unknown credits never receive synthetic units."""
    table = Counter({(0, 0): 1})
    seen = set()
    for row in courses:
        code, = row["codes"]
        require(code not in seen, "duplicate menu course")
        seen.add(code)
        units = row["units"]
        if units is not None:
            table.update({(k+1, u+units): n for (k, u), n in table.items() if u+units <= max(targets)})
    return [{"n": k, "units": u, "combinations": n} for (k, u), n in sorted(table.items())
            if u in targets and (counts is None or k in counts)]


def choices(group):
    for row in group:
        for code in row["codes"]:
            yield code, row


def track_options(doc, *, confirmed_units, require_topic=False):
    """Enumerate simple menu choices. Do not reuse a printed course number, even across topic variants."""
    k, g = doc["key"], doc["groups"]
    front = list(product(*(list(choices([row])) for row in g["required"])))
    extra = [()]
    electives = list(choices(g["electives"]))
    if k == "environment":
        extra = list(combinations(choices(g["choose_two"]), 2))
    if k == "data":
        electives += list(choices(g["required"][-1:]))
    if k == "nonprofit":
        electives += list(choices(g["topic"]))
    need = 3 if k == "data" else 2
    for core, add, optional in product(front, extra, combinations(electives, need)):
        if k == "nonprofit":
            topics = sum(r["line"] >= 511 for _, r in optional)
            if topics > 1 or (require_topic and not topics):
                continue
        sequence = core+add+optional
        if len({item[0] for item in sequence}) != len(sequence):
            continue
        if confirmed_units:
            if any(r["units"] is None or r["season_scope"] == "second_or_shared_review" and
                   course == r["codes"][0] for course, r in sequence):
                continue
            if sum(r["units"] for _, r in sequence) != 28:
                continue
        yield sequence


def cross_counts(track, cross):
    # A track course cannot also be counted towards a cross-cutting credit. Use code identity conservatively.
    results = []
    for confirmed_units in (False, True):
        for required in ((False, True) if track["key"] == "nonprofit" else (False,)):
            bases, full = 0, 0
            for selection in track_options(track, confirmed_units=confirmed_units, require_topic=required):
                bases += 1
                used = {x[0] for x in selection}
                full += sum(code not in used for code, _ in choices(cross))
            results.append({"require_topic": required, "all_track_units_explicit": confirmed_units,
                            "track_choices": bases, "with_distinct_cross": full})
    return results


def audit(docs):
    policy = docs["policy"]
    cross = policy["groups"]["cross"]
    comparisons = {k: cross_counts(docs[k], cross) for k in policy["conditions"]["tracks"]}
    urban, older = docs["urban"]["groups"], docs["oldurban"]["groups"]
    prev = {c for c, _ in choices(older["core"]+older["planning_core"])}
    new = {c for c, _ in choices(urban["core"])}
    red = docs["red"]["groups"]["electives"]
    return {"policy_tracks": comparisons,
            "analytics_split": {"line": 502, "electives": 12, "overview_line": 511, "overview_electives": 8},
            "urban_core_literal_differences": {"only_before": sorted(prev-new), "only_after": sorted(new-prev)},
            "urban_specialization_16_units": [
                {"specialization": key, "one_required_plus_two_options": 3,
                 "all_reviewed_slots_units": sorted({sum(x["units"] for x in [g]+list(pair)) for pair in
                     combinations(urban[key+"_options"], 2) for g in urban[key+"_required"]})}
                for key in ("transportation", "housing")],
            "old_urban_known_unit_counts": credit_counts(older["electives"], [16]),
            "red_elective_counts": credit_counts(red, [11, 12], [3, 4])}
