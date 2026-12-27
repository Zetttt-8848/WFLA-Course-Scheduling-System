"""Measure one emergency and compare the entire audit object against a cold replay."""
from __future__ import annotations

from datetime import datetime, timezone
import gc
from time import monotonic

from ..campus.audit import audit
from ..campus.disrupt import impact
from ..campus.protocol import digest, SPEC
from ..campus.runner import environment, peak_mib
from ..campus.schema import Invalid
from . import online, online_review, online_study, placement_cases, readonly
from .oracle import require

CUTOFF = online_study.CUTOFF


def compare_controls(archive, item):
    """Read only the old observations, after the run. Never supply them as solver hints."""
    ids = {}
    for method in online_study.METHODS:
        key = f"{item['N']}-{item['exposure']}-{method}"
        prior = archive["results"][key]
        for field in ("N", "exposure", "event", "original"):
            require(prior[field] == item[field], "Earlier and current inputs differ")
        for field in ("input", "impacts", "affected", "displaced", "upper"):
            require(prior["evidence"][field] == item["evidence"][field], "Different cold reference")
        s = prior["result"]
        ids[method] = dict(K=s["K"], recovered_offline=s["recovered_offline"],
                           recovered_by_deadline=s["recovered_by_deadline"],
                           seconds=prior["timing"]["total_s"], local_service=s["local_service"],
                           same_receipt=item["receipt"] == prior["receipt"], profile=digest(prior["host"]))
    return ids


def cold(doc, plan, event, candidate, first, report, receipt, hashes):
    """The ordinary, unmodified audit runs directly on the original impact reconstruction."""
    start = monotonic()
    context = impact(doc, plan, event)
    detected = monotonic()
    changed = context["changed"]
    affected, displaced = context["affected"], context["displaced"]
    original = audit(changed, candidate, affected=affected) if candidate is not None else None
    checked = monotonic()
    cold_hash = digest(original)
    indexed_hash = digest(first)
    equal = bool(original is not None and original == first and cold_hash == indexed_hash)
    fields = sorted(original) if original is not None else []
    different = sorted(k for k in (set(original or {}) | set(first or {}))
                       if k not in (original or {}) or k not in (first or {}) or original[k] != first[k])
    same_guard = bool(hashes and hashes["input_in"] == hashes["input_out"] ==
                      readonly.input_hash(changed, candidate, None, affected) and
                      hashes["source_in"] == hashes["source_out"] == readonly.source_hash())
    try:
        original_report = online_review.effects(changed, plan, affected, displaced, candidate, original)
        comparison = (original_report == report and
                      online_review.serialize(candidate, original_report) == receipt)
    except (Invalid, KeyError, ValueError, TypeError):
        comparison = False
    limits = online_review.upper(changed, plan, affected, displaced)
    safe = bool(original and original.get("valid") and original["hard_violations"] == 0 and
                original["K"] <= limits["overall_upper"] and report and
                len(report["recovered"]) <= limits["recovery_upper"])
    evidence = dict(input=digest(changed), impacts=digest(sorted(affected)), affected=len(affected),
                    displaced=sorted(displaced), upper=limits, original_hash=cold_hash,
                    indexed_hash=indexed_hash, fields=fields, differing_fields=different,
                    fields_equal=equal, guards_equal=same_guard, report_equal=comparison,
                    original_valid=safe, verified=bool(equal and same_guard and comparison and safe))
    timing = dict(impact_s=detected - start, full_audit_s=checked - detected, total_s=monotonic() - start)
    return evidence, timing


def score(prior, event, report, evidence, timing, peak):
    valid = evidence["verified"]
    result = online_review.score(prior, event, report if valid else None, evidence, timing, peak)
    result["all_fields_equal"] = evidence["fields_equal"]
    result["original_verified"] = valid
    if not valid:
        require(not result["local_service"] and not result["recovered_by_deadline"],
                "Incomplete audit given on-time credit")
    return result


def measure(n, k):
    host = environment()
    started = datetime.now(timezone.utc).isoformat()
    start = monotonic()
    d, before = placement_cases.system(n)
    generated = monotonic()
    ready = online.prepare(d, before, CUTOFF)
    prepared = monotonic()
    event = placement_cases.incident(d, before, k)
    require(event["cutoff"] == CUTOFF, "Different delivery horizon")
    disclosed = monotonic()
    failure = None
    review = report = candidate = None
    trace = dict(status="FAILED", seed=SPEC["seeds"]["stress"], worker_count=1,
                 memory_mib=SPEC["budgets"]["stress"]["memory_mib"], audit_s=None)
    indexes = {}
    try:
        attempt, indexes = readonly.repair(ready, event)
        checked = monotonic()
        changed, displaced, affected, candidate, review, trace = attempt
        report = online_review.effects(changed, before, affected, displaced, candidate, review)
        del attempt, changed, displaced, affected
    except (readonly.IntegrityError, Invalid, ValueError, TypeError, KeyError) as exc:
        # An invalid or missing delivery is never credited. Preserve the case
        # for cold accounting while withholding any unvalidated plan.
        failure = type(exc).__name__
        checked = monotonic()
        candidate = report = review = None
        indexes = {}
    accounted = monotonic()
    receipt = online_review.serialize(candidate, report)
    end = monotonic()
    peak = peak_mib()
    timing = dict(generation_s=generated - start, preparation_s=prepared - generated,
                  event_generation_s=disclosed - prepared, solve_and_check_s=checked - disclosed,
                  effects_s=accounted - checked, serialization_s=end - accounted, total_s=end - disclosed)
    difference = online_study.delta(before, candidate, report)
    del ready, candidate
    gc.collect()
    restored = online_study.decode(before, difference)
    evidence, times = cold(d, before, event, restored, review, report, receipt, indexes)
    outcome = score(before, event, report, evidence, timing, peak)
    return dict(N=n, exposure=k, host=host, started_utc=started, original=digest(before),
                event=digest(event), receipt=receipt, difference=difference, report=report,
                trace=trace, timing=timing, peak_mib=peak, cold=times, evidence=evidence,
                indices=indexes, result=outcome, failure=failure)


def replay_case(doc, before, item):
    """No solving. Recheck the timed candidate, then rerun original impact and audit."""
    event = placement_cases.incident(doc, before, item["exposure"])
    require(item["event"] == digest(event) and item["original"] == digest(before),
            "Earlier event IDs or terms changed")
    plan = online_study.decode(before, item["difference"])
    # Reconstruct the event-facing input from immutable pre-event indexes.
    checked = None
    hashes = {}
    if plan is not None:
        ready = online.prepare(doc, before, CUTOFF)
        changed, _, affected, _ = online.disclose(ready, event)
        checked, hashes = readonly.check(changed, plan, affected=affected)
        for key in ("input_in", "input_out", "source_in", "source_out", "indices", "hits", "avoidable_key_reads"):
            require(hashes[key] == item["indices"][key], "Altered guard or reuse report")
        del changed, ready, affected
        gc.collect()
    evidence, _ = cold(doc, before, event, plan, checked, item["report"], item["receipt"], hashes)
    outcome = score(before, event, item["report"], evidence, item["timing"], item["peak_mib"])
    require(outcome == item["result"] and item["evidence"] == evidence, "Independent cold review changed")
