"""Partial course-position and policy checks. Every output is about a template."""
from __future__ import annotations

from collections import defaultdict
from copy import deepcopy
from itertools import product

from ...verify import require


def variants(plan):
    """Enumerate only named alternatives. Unknown elective slots remain in place."""
    cells = [cell for t in plan["terms"] for cell in t["items"]]
    domains = [c["choices"] or [[]] for c in cells]
    for values in product(*domains):
        out = deepcopy(plan)
        selected = iter(values)
        for t in out["terms"]:
            for item in t["items"]:
                item["selected"] = list(next(selected))
        yield out


def chemistry_routes(rules):
    """Enumerate named 17-unit alternatives without authorizing mixtures."""
    chem = rules["chemistry"]
    yield {"group": "standard", "credits": dict(chem["standard"])}
    replacement = chem["all_or_none"]
    for label in replacement["labels"]:
        yield {"group": "1800", "credits": {**replacement["required"], label: replacement["units"]}}


def _present(t):
    labels = set()
    for item in t["items"]:
        if item["kind"] == "one_of":
            require(item.get("selected") in item["choices"], "choose an alternative before screening")
        labels.update(item.get("selected", item["codes"]))
        labels.update(item["labels"])
    return labels


def _matches(alternatives, present):
    for c in alternatives:
        if c in present:
            return True
        if c == "CS 111X" and any(f"CS 111{n}" in present for n in (0, 1, 2, 3)):
            return True
    return False


def screen(plan, rules, *, edition=None, co_mode="prior_or_same"):
    """Assume the printed prior credit block. Never infer permission or a passing grade.

    A pair in the same semester but explicitly required as prior is flagged separately.
    Earlier credit for a co-requisite is only accepted in the indicated scenario.
    """
    require(co_mode in {"prior_or_same", "same_only"}, "unknown co-requisite mode")
    selected = edition or plan["prerequisite_document"]
    require(selected in rules["course_rules"], "unknown document")
    req = rules["course_rules"][selected]
    prior = _present(plan["prior_block"]) if plan.get("prior_block") else set()
    findings = []
    topics = rules["special_topics"]["courses"]
    checks = defaultdict(int)
    for i, term in enumerate(plan["terms"], 1):
        current = _present(term)
        for code in sorted(current):
            if code not in req:
                if code in topics:
                    findings.append({"code": code, "position": i, "issue": "special_topic_requires_review"})
                continue
            for phase in ("before", "co"):
                for alternatives in req[code][phase]:
                    checks[phase] += 1
                    if phase == "before" and _matches(alternatives, prior):
                        continue
                    if phase == "co" and _matches(alternatives, current):
                        continue
                    if phase == "co" and _matches(alternatives, prior):
                        if co_mode == "prior_or_same":
                            checks["co_earlier_credit"] += 1
                            continue
                        issue = "co_in_earlier_position"
                    elif phase == "before" and _matches(alternatives, current):
                        issue = "prior_in_same_position"
                    elif "year4plus_chem_or_bme" in alternatives:
                        issue = "standing_or_permission_unconfirmed"
                    else:
                        issue = "not_observed_or_permission"
                    findings.append({"code": code, "position": i, "issue": issue,
                                     "phase": phase, "alternatives": alternatives})
        prior |= current
    return {"edition": selected, "co_mode": co_mode, "checks": dict(checks), "review": findings,
            "status": "partial_template_screen"}


def progression(rules, *, low_pass_count, fail_count):
    """Counts only, scoped to the ten progression and twelve core courses in the web guidance."""
    rule = rules["web_progression"]
    require(type(low_pass_count) is int and type(fail_count) is int and
            0 <= low_pass_count <= len(rule["prerequisite_set"]) and
            0 <= fail_count and low_pass_count+fail_count <= len(rule["core"]), "course counts")
    if low_pass_count >= rule["probation_min_low_pass"] or (fail_count and low_pass_count):
        outcome = "probation"
    elif fail_count > 1:
        outcome = "review_multiple_failures"
    elif low_pass_count == rule["warning_at_low_pass"]:
        outcome = "warning"
    else:
        outcome = "other_requirements_still_apply"
    return {"status": outcome, "retake_required": bool(fail_count),
            "new_core_blocked_by_probation": True if outcome == "probation" else None}
