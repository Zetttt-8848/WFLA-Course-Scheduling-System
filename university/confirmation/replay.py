"""Offline re-adjudication. No solver search, supplied K/N or best-of selection."""
from __future__ import annotations

from ..campus.audit import audit
from ..campus.disrupt import impact, quarantine
from ..campus.incidents import _old_loads
from ..campus.metrics import comparison, measure
from ..campus.protocol import digest, freeze, group_counts, cohort
from ..campus.recovery import changes
from ..campus.schema import check
from .custody import verify
from .registration import ACTIONS, EXTREME, REPAIRS, UNITS, instant, keys, rebuild
from .service import budget, classify, numeric, recovery

SCORES = ("required", "required_met", "required_rate", "choice_total", "first_choices",
          "primary_rate", "approved_alternatives", "alternative_rate", "open_count",
          "candidate_sections", "teachers_used")


def _arm_contract(arm, original, ctx, plan):
    """Catch leakage between the published, withdrawal-only and local comparisons."""
    if ctx is None:
        if arm == "published":
            check(original["published"] == plan["open"], "Reference timetable moved")
        return
    base = ctx["baseline"]
    if arm == "none":
        expected, _ = quarantine(ctx["changed"], base, ctx["diagnostic"])
        check(digest(expected) == digest(plan), "Withdrawal swapped an assignment")
    elif arm == "local":
        old = base["open"]
        # Independently reconstruct the boundary of the local search.
        d = ctx["changed"]
        affected_courses = {s["course"] for s in d["sections"] if s["id"] in ctx["displaced"]}
        codes = {code for p in d["students"] if p["id"] in ctx["entrants"]
                 for request in p.get("requests", []) for code in request["courses"]}
        affected_courses.update(c["id"] for c in d["courses"]
                                if {c["id"], *c.get("aliases", [])} & codes)
        for s in d["sections"]:
            k = s["id"]
            if k not in ctx["displaced"] and (k in old or s["course"] not in affected_courses):
                check(old.get(k) == plan["open"].get(k), "Local arm moved an unrelated class")
        for person in set(ctx["before"]["outcomes"]) - ctx["touched"]:
            check(plan["assignments"][person] == base["assignments"][person],
                  "Local arm moved an unrelated student")


def _fingerprint(report, loads):
    if report is None:
        return None
    result = dict(audit=digest(report), hard_violations=report["hard_violations"],
                  K=report["K"], N=report["N"])
    if loads is not None:
        result["loads"] = digest(loads)
    return result


def _event(study, doc, plan, recipe, unit):
    check(digest(recipe) == study["incidents"][unit]["recipe"], "Different incident recipe")
    event = {**recipe, "input_hash": digest(doc), "original_hash": digest(plan)}
    ctx = impact(doc, plan, event)
    old = set(ctx["before"]["outcomes"])
    allowed = {p["id"] for p in recipe["new_students"]}
    check(ctx["entrants"] == allowed and not allowed & old, "Entrants changed")
    check(set(cohort(ctx["changed"])[0]) == old | allowed, "A prior request disappeared")
    expected = dict(event=digest(event),
                    victims={k: sorted(ctx[k]) for k in ("affected", "entrants", "intact",
                                                          "staff", "displaced", "touched")},
                    errors=digest(ctx["diagnostic"]["errors"]),
                    rollback=dict(required_original=digest(doc), required_plan=digest(plan),
                                  must_recheck_restored_resources=True))
    return ctx, event, expected, _old_loads(doc, plan, ctx, event)


def _change(item, study, unit, shock, audit_result, clock):
    """Rebuild the delivery digest and separately score the longer end-to-end clock."""
    ctx, event, expected, previous_loads = shock
    raw = item["disruption"]
    keys(raw, (*expected, "change"), "disruption report")
    check(digest({k: raw[k] for k in expected}) == digest(expected), "Original impact or rollback changed")
    inner = raw["change"]["recovery_s"]
    check(numeric(inner) and inner <= clock["runtime_s"], "Inconsistent recovery time")
    maximum = study["incidents"][unit]
    limits = dict(max_changed_share=maximum["max_changed_share"], recovery_seconds=maximum["seconds"])
    rss = item["job"]["peak_mib"]
    within = numeric(rss) and 0 < rss <= study["limits"]["memory_mib"]
    valid = audit_result is not None and audit_result["valid"]
    # The nested engine uses its own, earlier candidate clock, before serialization.
    qualified = (valid and within and 100*audit_result["K"] >= 95*audit_result["N"]
                 and audit_result["N"] > 0 and item["job"]["candidate_s"] <= study["limits"]["seconds"])
    bundle = dict(audit=audit_result, solver=dict(plan=item["plan"]),
                  summary=dict(within_memory=within, threshold_met=qualified))
    calculated = changes(ctx, event, bundle, previous_loads, limits, inner)
    check(digest(calculated) == digest(raw["change"]), "Altered repair details")
    if not valid:
        return dict(affected=len(ctx["affected"]), affected_ids=sorted(ctx["affected"]),
                    recovered=None, recovery_ok=False, newly_unserved=None)
    actual = recovery(study, unit, ctx, item["plan"], audit_result, clock["within_budget"])
    for name in ("affected_ids", "newly_unserved_ids", "new_N", "new_K", "incumbent_K",
                 "incumbent_N", "changed_sections", "within_change_limit"):
        check(calculated[name] == actual[name], "Independent recovery recount disagrees")
    actual["edits"] = calculated["edits"]
    for name in ("instructor_effects", "previously_unaffected_students_changed",
                 "previously_unaffected_instructors_changed", "reallocated_ids"):
        actual[name] = calculated[name]
    return actual


def _evaluate(action, study, original, unit, arm, target, manifest, shock):
    clock = budget(study, action, unit, arm)
    item = action["result"]
    ctx = None if shock is None else shock[0]
    plan = item["plan"]
    check(not item["error"] or plan is None, "A failed attempt cannot publish a plan")
    if item["error"] is None:
        check(item["census"] == digest(manifest), "Changed post-event population or resources")
    if ctx is None:
        check(item["disruption"] is None, "Unexpected incident")
    population = manifest["N"]
    affected = ctx["affected"] if ctx else ()
    report = audit(target, plan, manifest, affected) if plan is not None else None
    valid = report is not None and report["valid"]
    loads, complete, hard = None, None, None
    results = dict(N=population, affected=len(affected) if ctx else None, recovered=None,
                   newly_unserved=None, student_load_p95=None, instructor_load_p95=None,
                   groups=None, worst=None, error=item["error"], **clock)
    if report is not None:
        hard = report["hard_violations"]
        results["violations"] = report["errors"]
        if valid:
            _arm_contract(arm, original, ctx, plan)
            ledger = report["outcomes"]
            check(sorted(ledger) == manifest["member_ids"] and report["N"] == population,
                  "Roster not fully audited")
            complete = sum(v["complete"] is True for v in ledger.values())
            check(report["K"] == complete and hard == 0, "Incorrect service count")
            groups = group_counts(cohort(target)[0], ledger, affected)
            check(groups == report["groups"], "Inconsistent group data")
            results.update({field:report[field] for field in SCORES}, groups=groups,
                           groups_below=sum(g["threshold_met"] is False for g in groups),
                           worst=groups[0] if groups else None)
            loads = measure(target, report)
            for who in ("student", "instructor"):
                results[who + "_load_p95"] = loads[who]["all"]["peak"]["p95"]
    reviewed = _fingerprint(report, loads if ctx is None else None)
    check(digest(item["report"]) == digest(reviewed), "Posted audit or workload differs from replay")
    if ctx and item["error"] is None:
        results.update(_change(item, study, unit, shock, report, clock))
    nominated = arm == study["normal" if unit == "normal" else "remedy"]
    decision = classify(population, complete, hard, valid, clock["within_budget"],
                        results.get("recovery_ok", True), study["channel"] == "confirmation",
                        nominated and unit != EXTREME)
    results.update(K=complete, hard_violations=hard, scenario_id=unit, arm=arm, nominated=nominated,
                   required_unit=unit != EXTREME, **decision)
    return results, (report, loads) if valid else None


def adjudicate(doc, recipes, study, trust, receipts, trial):
    """Verify the external chain before allowing any formal field to be evaluated."""
    rebuild(doc, recipes, study)
    verify(study, trust, receipts, trial=trial)
    keys(trial, ("started_utc", "finished_utc", "study", "preflight", "attempt",
                 "actions", "blocked"), "trial")
    check(type(trial["attempt"]) is int and trial["attempt"] == 1 and trial["study"] == digest(study)
          and trial["preflight"] == digest({r: receipts[r] for r in ("freeze", "start")}),
          "Wrong study, release chain or attempt")
    check(isinstance(trial["actions"], list), "Ordered trial records required")
    choices, arms, comparisons, normals = {}, [], {}, {}
    offset, original = 0, None
    for unit in UNITS:
        if unit != "normal" and original is None:
            check(trial["blocked"] == "invalid_nominated_original", "Undocumented missing comparison")
            choices[unit] = dict(scenario_id=unit, arm=study["remedy"], pass_95=None, threshold_met=None,
                                 status="no_valid_start", N=study["N"] + len(recipes[unit]["new_students"]),
                                 K=None, required_unit=unit != EXTREME)
            continue
        shock = None if unit == "normal" else _event(study, doc, original, recipes[unit], unit)
        target = doc if shock is None else shock[0]["changed"]
        manifest = freeze(target, variant=study["variant"])
        for arm in ACTIONS if unit == "normal" else REPAIRS:
            check(offset < len(trial["actions"]), "Missing comparison")
            action = trial["actions"][offset]
            row, details = _evaluate(action, study, doc, unit, arm, target, manifest, shock)
            arms.append(row)
            offset += 1
            if row["nominated"]:
                choices[unit] = row
            if unit == "normal" and details is not None:
                normals[arm] = details
                if row["nominated"]:
                    original = action["result"]["plan"]
    check(offset == len(trial["actions"]) and (original is None or trial["blocked"] is None),
          "Extra trial or inconsistent termination")
    duration = (instant(trial["finished_utc"]) - instant(trial["started_utc"])).total_seconds()
    check(sum(x["delivery_ns"] for x in trial["actions"]) <= (duration + .005) * 1e9,
          "Clocks exceed observed sequence")
    for a, first in normals.items():
        for b, second in normals.items():
            if a in ("published", "coverage") and ACTIONS.index(b) > ACTIONS.index(a):
                comparisons[a + "/" + b] = comparison(first[0], second[0], first[1], second[1])
    missing = [unit for unit in UNITS[:-1] if choices[unit]["pass_95"] is None]
    failed = [unit for unit in UNITS[:-1] if choices[unit]["pass_95"] is False]
    verdict = False if failed else None if missing else True
    return dict(run_id=study["run_id"], school_id=doc["school_id"], term=doc["term"],
                evidence_type=doc["evidence_type"], study=digest(study), trial=digest(trial),
                required=list(UNITS[:-1]), unverified=missing, failed=failed,
                pass_95=verdict, choices=choices, arms=arms, comparisons=comparisons)
