"""Recount timely service from independently audited identities, never from logged totals."""
from __future__ import annotations

import json
from math import isfinite

from ..campus.protocol import at_least, digest
from ..campus.schema import check, number
from .registration import keys


def numeric(x):
    return type(x) in (int, float) and isfinite(x) and x >= 0


def budget(study, action, unit, arm):
    keys(action, ("result", "delivery_ns", "bytes", "rss_mib"), "action envelope")
    payload = action["result"]
    keys(payload, ("arm", "scenario_id", "study", "plan", "job", "census", "report",
                   "disruption", "error"), "delivery")
    check((payload["scenario_id"], payload["arm"], payload["study"]) ==
          (unit, arm, digest(study)), "Changed, duplicated or omitted action")
    encoded = json.dumps(payload, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode("utf8")
    check(type(action["bytes"]) is int and action["bytes"] == len(encoded), "Serialization size changed")
    nanos = action["delivery_ns"]
    check(type(nanos) is int and nanos > 0, "Positive delivery clock required")
    limit = study["limits"]
    seconds = limit["seconds"] if unit == "normal" else study["incidents"][unit]["seconds"]
    observed = action["rss_mib"]
    memory_ok = numeric(observed) and 0 < observed <= limit["memory_mib"]
    job = payload["job"]
    if payload["error"] is None:
        check(type(job) is dict and number(job["seed"]) and job["seed"] == study["seed"]
              and number(job["workers"], 1, limit["workers"])
              and number(job["memory_mib"], 1, limit["memory_mib"])
              and numeric(job["seconds"]) and job["seconds"] <= limit["seconds"],
              "Unregistered engine limits")
        mode = arm.split("-")[0] if unit == "normal" else ("none" if arm == "none" else "coverage")
        weights = None if mode == "none" else {"balanced-2-1":[2,1], "balanced-1-2":[1,2]}.get(arm, [1,1])
        check(job["mode"] == mode and digest(job["weights"]) == digest(weights), "Objective changed")
        if mode != "none":
            check(job["seconds"] <= seconds, "Search limit exceeds delivery limit")
        memory_ok = (memory_ok and numeric(job["peak_mib"]) and 0 < job["peak_mib"] <= observed)
        if payload["plan"] is not None:
            check(numeric(job["candidate_s"]) and job["candidate_s"] <= nanos / 1e9,
                  "Missing or impossible candidate time")
    return dict(runtime_s=nanos / 1e9, limit_s=seconds, memory_mib=observed, within_memory=memory_ok,
                within_budget=memory_ok and nanos <= seconds * 1_000_000_000)


def recovery(study, unit, ctx, plan, audit, on_time):
    """Independent set accounting. Count no post-deadline arrivals as timely."""
    baseline = ctx["baseline"]
    before = ctx["before"]["outcomes"]
    good = {k for k, r in before.items() if r["complete"]}
    victims = {k for k in good if not ctx["diagnostic"]["outcomes"][k]["complete"]}
    entrants = set(ctx["entrants"])
    check(victims == ctx["affected"] and good - victims == ctx["intact"], "Impact cohort changed")
    check(not entrants & before.keys() and audit["outcomes"].keys() == before.keys() | entrants,
          "Old or new demand lost")
    complete = {k for k, r in audit["outcomes"].items() if r["complete"]}
    lost = good - victims - complete
    moves = {s for s in set(baseline["open"]) | set(plan["open"])
             if baseline["open"].get(s) != plan["open"].get(s)}
    changed_limit = study["incidents"][unit]["max_changed_share"]
    # Registered fractions are integral percentages. Do not round a realized rate.
    percent = round(100 * changed_limit)
    check(percent / 100 == changed_limit, "Nonintegral change percentage")
    move_ok = 100 * len(moves) <= percent * len(baseline["open"])
    recovered = victims & complete if on_time else set()
    floor = at_least(len(recovered), len(victims), study["recovery_floor"])
    return dict(affected=len(victims), recovered=len(recovered), raw_recovered=len(victims & complete),
                affected_ids=sorted(victims), recovered_ids=sorted(recovered),
                recovery_rate=len(recovered)/len(victims) if victims else None,
                victim_threshold=floor, newly_unserved=len(lost), newly_unserved_ids=sorted(lost),
                new_N=len(entrants), new_K=len(entrants & complete),
                incumbent_N=len(before), incumbent_K=len(complete - entrants),
                changed_sections=len(moves), changed_ids=sorted(moves), within_change_limit=move_ok,
                recovery_ok=bool(on_time and floor is not False and move_ok and
                                 len(lost) <= study["new_losses_allowed"]))


def classify(n, k, hard, valid, in_time, recovered, formal, required):
    """A reported failure remains visible. N=0 and nonformal results never get a formal value."""
    check(type(n) is int and n >= 0, "Invalid denominator")
    ratio = at_least(k, n) if k is not None else None
    if not n:
        return dict(threshold_met=None, pass_95=None, status="not_evaluable")
    passed = (valid is True and type(hard) is int and hard == 0 and ratio is True
              and in_time is True and recovered is True)
    reason = ("no_candidate" if k is None and hard is None else "invalid" if not valid or hard != 0
              else "budget_exceeded" if not in_time else "below_threshold" if not ratio
              else "recovery_failed" if not recovered else "verified" if formal and required
              else "observed_only")
    return dict(threshold_met=passed, pass_95=passed if formal and required else None, status=reason)
