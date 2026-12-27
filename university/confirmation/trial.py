"""Single-attempt local execution. Nominations never depend on the trial results."""
from __future__ import annotations

import json
from time import monotonic_ns

from ..campus.audit import audit
from ..campus.metrics import measure
from ..campus.protocol import digest, freeze
from ..campus.recovery import repair
from ..campus.runner import execute, peak_mib
from ..campus.schema import Invalid, check
from .custody import verify
from .registration import ACTIONS, REPAIRS, UNITS, host, rebuild, utc


def action_config(name):
    if name.startswith("balanced-"):
        return "balanced", {"weights": tuple(map(int, name.split("-")[1:]))}
    return name, {}


def bind(doc, plan, recipe):
    return {**recipe, "input_hash": digest(doc), "original_hash": digest(plan)}


def materialize(started, result):
    # Deliver a serialized plan, audit counts and impact report before stopping the clock.
    encoded = json.dumps(result, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode("utf8")
    memory = peak_mib()
    elapsed = monotonic_ns() - started
    return dict(result=result, bytes=len(encoded), delivery_ns=elapsed, rss_mib=memory)


def attempt(doc, study, unit, arm, *, original=None, recipe=None):
    """Each action includes its own incident processing. Late plans remain inspectable."""
    start = monotonic_ns()
    variant = study["variant"]
    payload = dict(arm=arm, scenario_id=unit, study=digest(study), plan=None,
                   job=None, census=None, report=None, disruption=None, error=None)
    try:
        if unit == "normal":
            name, config = action_config(arm)
            solution = execute(doc, mode=name, variant=variant, **config)
            target = doc
        else:
            event = bind(doc, original, recipe)
            result = repair(doc, original, event, variant=variant, strategies=(arm,), service_first=True)
            solution = result["methods"][arm]
            target = result["changed"]
            # Keep the inner-clock result for diagnosis. Replay recomputes actual timely service.
            payload["disruption"] = dict(event=digest(event), victims=result["impact"],
                                         errors=digest(result["raw_errors"]), rollback=result["rollback"],
                                         change=solution["change"])
        raw = solution["solver"]
        payload["job"] = {k: raw.get(k) for k in (
            "mode", "seed", "workers", "seconds", "memory_mib", "status", "stages",
            "weights", "runtime_s", "candidate_s", "peak_mib")}
        payload["plan"] = raw["plan"]
        payload["census"] = digest(solution["manifest"])
        a = solution["audit"]
        if a is not None:
            payload["report"] = dict(audit=digest(a), hard_violations=a["hard_violations"], K=a["K"], N=a["N"])
            if a["valid"] and unit == "normal":
                payload["report"]["loads"] = digest(measure(target, a))
    except (Invalid, KeyError, ValueError, OverflowError, RuntimeError, TypeError, MemoryError) as error:
        # The private archive preserves the fault. A failed action cannot trigger a retry.
        payload["error"] = dict(kind=type(error).__name__, message=str(error))
    return materialize(start, payload)


def run(doc, recipes, study, trust, reviews, *, checkpoint=None):
    rebuild(doc, recipes, study)
    verify(study, trust, reviews)
    check(digest(host()) == digest(study["machine"]), "Execution machine or revision changed")
    result = dict(started_utc=utc(), study=digest(study), preflight=digest(reviews),
                  attempt=1, actions=[], blocked=None)
    baseline = None
    for unit in UNITS:
        if unit != "normal" and baseline is None:
            result["blocked"] = "invalid_nominated_original"
            break
        for arm in ACTIONS if unit == "normal" else REPAIRS:
            record = attempt(doc, study, unit, arm, original=baseline, recipe=recipes.get(unit))
            result["actions"].append(record)
            if checkpoint:
                checkpoint(len(result["actions"]), record)
            if unit == "normal" and arm == study["normal"]:
                delivered = record["result"]
                plan = delivered["plan"]
                if delivered["error"] is None and plan and audit(
                        doc, plan, freeze(doc, variant=study["variant"]))["valid"]:
                    baseline = plan
    result["finished_utc"] = utc()
    return result
