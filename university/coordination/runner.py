"""Opt-in replacements for campus.runner.execute and campus.recovery.repair."""
from __future__ import annotations

from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from time import monotonic

from ..campus.disrupt import impact
from ..campus.incidents import _old_loads
from ..campus.protocol import SPEC, at_least, digest, freeze
from ..campus.recovery import _limits, _quarantine_report, _targets, changes
from ..campus.runner import environment, peak_mib, signpost
from ..campus.schema import Invalid, validate
from .allocation import gaps
from .engine import solve


@lru_cache(maxsize=1)
def provenance():
    here = Path(__file__).parent
    files = ("__init__.py", "engine.py", "allocation.py", "runner.py", "preregistration.json")
    source = {name: (here / name).read_text("utf8") for name in files}
    return {**environment(), "coordination_sha256": digest(source)}


def verify(doc, manifest, raw, *, affected=(), before=None, preserve=(), fixed=None,
           locked_people=()):
    """Independent campus-1 replay, including decoded IDs and repair protections."""
    review, summary = signpost(doc, manifest, raw, affected=affected)
    if raw["plan"] is None:
        return review, summary
    if not review or not review["valid"]:
        raise Invalid("Failed independent campus audit")
    outcomes = review["outcomes"]
    complete = {uid for uid, row in outcomes.items() if row["complete"] is True}
    if digest(sorted(complete)) != raw["completion_hash"] or set(preserve) - complete:
        raise Invalid("Wrong completion flow or lost protected students")
    if any(raw["plan"]["open"].get(sid) != oid for sid, oid in (fixed or {}).items()):
        raise Invalid("An immutable placement changed")
    if any(raw["plan"]["assignments"][uid] != before["assignments"][uid]
           for uid in locked_people):
        raise Invalid("An immutable enrollment changed")
    summary["equity"] = gaps(review, raw["individual_bounds"])
    return review, summary


def execute(doc, *, mode="fair_flow", variant="development", manifest=None,
            seconds_left=None, **config):
    """Return the original evidence format with added group ceilings and deficits."""
    validate(doc)
    m = freeze(doc, variant=variant)
    if manifest is not None and m != manifest:
        raise Invalid("Frozen registration and experiment differ")
    meta = provenance()
    started = datetime.now(timezone.utc).isoformat()
    limits = m["limits"].copy()
    if seconds_left is not None:
        limits["seconds"] = max(0, min(limits["seconds"], seconds_left))
    for key in ("preserve", "locked_people", "affected", "entrant_target"):
        if key in config:
            config[key] = frozenset(config[key])
    raw = solve(doc, mode=mode, seed=m["seed"], **limits, **config)
    raw["peak_mib"] = peak_mib()
    before = monotonic()
    keys = ("affected", "before", "preserve", "fixed", "locked_people")
    review, summary = verify(doc, m, raw, **{k: config[k] for k in keys if k in config})
    return dict(manifest=m, solver=raw, audit=review, summary=summary, environment=meta,
                started_utc=started, audit_s=monotonic() - before)


def independent_entry_check(change):
    """Apply the entrant test to all methods, including reference methods."""
    if "new_K" not in change:
        return {**change, "entrant_threshold": None, "all_service_tests": False}
    fresh_ok = at_least(change["new_K"], change["new_N"])
    return {**change, "entrant_threshold": fresh_ok,
            "all_service_tests": bool(change["combined_threshold"] and fresh_ok is not False)}


def repair(doc, plan, event, *, strategies=None, variant="development", mode="fair_flow"):
    """Price all methods against one original roster and one dated incident.

    The event deadline includes impact assessment, solving, independent audit
    and change accounting. Stage a solution for diagnostics even when it
    misses a service target. Never interpret such a result as acceptance.
    """
    start = monotonic()
    context = impact(doc, plan, event)
    changed = context["changed"]
    manifest = freeze(changed, variant=variant)
    if manifest["N"] != context["before"]["N"] + len(context["entrants"]):
        raise Invalid("Demand changed outside the registered event")
    old_loads = _old_loads(doc, plan, context, event)
    limits = _limits(event)
    budget = limits["recovery_seconds"]
    ceiling = round(100 * limits["max_changed_share"]) * len(plan["open"]) // 100
    shared = monotonic() - start
    methods = {}
    for method in strategies or SPEC["repairs"]:
        clock = monotonic()
        if method == "none":
            b = _quarantine_report(context, manifest)
        else:
            fixed, locked = _targets(context, method)
            remaining = budget - shared - (monotonic() - clock) - min(1.0, .05 * budget)
            b = execute(changed, mode=mode, variant=variant, manifest=manifest, before=plan,
                        affected=context["affected"], preserve=context["intact"],
                        fixed=fixed, locked_people=locked, seconds_left=remaining,
                        change_ceiling=ceiling, entrant_target=context["entrants"])
        elapsed = monotonic() - clock + shared
        change = changes(context, event, b, old_loads, limits, elapsed)
        elapsed = monotonic() - clock + shared
        if elapsed > budget and change.get("within_deadline"):
            change = changes(context, event, b, old_loads, limits, elapsed)
        change["recovery_s"] = elapsed
        b["change"] = independent_entry_check(change)
        methods[method] = b
    keys = ("affected", "entrants", "intact", "staff", "displaced", "touched")
    return dict(event=event, changed=changed, manifest=manifest, methods=methods,
                detection_s=shared, raw_errors=context["diagnostic"]["errors"],
                impact={k: sorted(context[k]) for k in keys},
                rollback=dict(required_original=digest(doc), required_plan=digest(plan),
                              must_recheck_restored_resources=True))
