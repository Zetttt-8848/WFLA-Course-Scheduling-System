"""Independent, identity-preserving review of the synthetic appointment candidates."""
from __future__ import annotations

from math import isfinite

from ..campus.protocol import digest
from . import calendar_routing as routing, calendar_routing_study as source
from . import calendar_comfort as method, calendar_comfort_audit as audit
from .oracle import require


def reference(item, checksums):
    """Rebuild the same blind input without using a comparative plan for search."""
    doc, blind, manifest, _, _, identity = routing.prepare(item["school"], checksums)
    require(identity == item["identity"], "Input manifest or calendar changed")
    body = source.details(item)
    raw, checked = routing.replay(blind, manifest, body["certificate"])
    evidence, loads, _ = routing.candidate(doc, blind, manifest, raw, checked)
    require(digest(evidence) == digest(dict(body["evidence"], controls={})),
            "Prior full witness or daily measures differ")
    require(checked["valid"] and checked["K"] == item["result"]["K"]
            and checked["N"] == identity["N"] and checked["hard_violations"] == 0
            and checked["K"] == sum(row["complete"] is True for row in checked["outcomes"].values()),
            "Unverified prior awards")
    return doc, blind, raw["plan"], checked, loads


def eligibility(item):
    score = item["result"]
    if item["failure"] or item["proof"] is None or score["K"] is None:
        return "unavailable"
    if score["hard_violations"] != 0:
        return "invalid"
    if not score["within_memory"]:
        return "source_memory"
    t = score["candidate_s"]
    if t is None or not 0 <= t <= item["identity"]["limits"]["seconds"]:
        return "source_time"
    # A valid, partial or subthreshold source must still be analyzed.
    return None


def observed(item):
    fields = ("K", "N", "hard_violations", "status", "status_solver", "candidate_s",
              "within_memory", "threshold_met", "raw_arithmetic", "required", "required_met",
              "first_choices", "approved_alternatives", "groups_below", "worst", "pass_95")
    out = {k: item["result"].get(k) for k in fields}
    out["blocked"] = eligibility(item)
    return out


def summary_inputs(original):
    _, _, plan, checked, loads = original
    return dict(assignments=digest(plan["assignments"]), outcomes=digest(checked["outcomes"]),
                reference=digest(checked), positions=digest(plan["open"]), groups=loads["groups"],
                section_count=len(plan["open"]), seats=digest(checked["occupancy"]),
                intensity_sources=loads["intensity_sources"],
                roles={role: dict(roster=digest(loads[role]["people"]), N=len(loads[role]["people"]),
                                  active=len(loads[role]["active_ids"]),
                                  membership=digest(loads[role]["active_ids"]))
                       for role in method.ROLES},
                objectives={key: method.encoded(rank) for key, rank in method.objectives(loads, False, 0).items()})


def adjudicate(original, search):
    before = summary_inputs(original)
    final = {}
    for key, entry in search["winners"].items():
        oid = digest(entry["open"])
        if oid not in final:
            final[oid], _ = audit.winner(*original, entry)
        result = final[oid]
        require(result["audit"]["assignments"] == before["assignments"]
                and result["audit"]["outcomes"] == before["outcomes"]
                and entry["primary"] == result["primary"], "Roster or measured award difference")
    return dict(before=before, schedules=final, search=search, pass_95=None)


def duration(x):
    return type(x) in (int, float) and isfinite(x) and x >= 0


def verify_receipt(search, seconds):
    state, proof, n = search["status"], search["proof"], search["domain"]
    require(state in ("complete", "timeout") and type(n) is int and 1 <= n <= method.MAX_DOMAIN,
            "Invalid search status or product")
    elapsed = search["elapsed_s"]
    counts, tested = proof["categories"], proof["examined"]
    require(set(counts) == set(method.BUCKETS) and all(type(x) is int and x >= 0 for x in counts.values())
            and type(tested) is int and 0 <= tested == sum(counts.values()) <= n
            and type(proof["primary"]) is int and 0 <= proof["primary"] <= counts["protected"]
            and (not tested or proof["primary"] < counts["protected"]),
            "Missing menu members or original incumbent")
    require(duration(elapsed) and (state == "complete") == (tested == n and elapsed <= seconds)
            and (state != "timeout" or elapsed >= seconds)
            and set(search["admitted_s"]) == set(search["winners"]) == set(method.WEIGHTS),
            "Incorrect search budget or missing comparison")
    for key, winner in search["winners"].items():
        t, idx = search["admitted_s"][key], winner["index"]
        require(duration(t) and t <= elapsed and t < seconds and type(idx) is int
                and (idx == 0 and t == 0 or 0 < idx < tested)
                and winner["primary"] is (proof["primary"] > 0),
                "Late, missing or incorrectly prioritized candidate")


def extremes(groups):
    cells = [(g["peak"]["p95"], g) for g in groups if g["K"] and g["peak"]["n"] == g["K"]]
    if not cells:
        return None
    peak = max(x[0] for x in cells)
    tied = [g for value, g in cells if value == peak]
    first = tied[0]
    return dict(p95=peak, ties=len(tied), axis=first["axis"], labels=first["labels"],
                K=first["K"], N=first["N"])


def role_summary(data, expected):
    whole, active, days = data["population"], data["common_active"], data["day_counts"]
    require(data["before"] == expected["roster"]
            and data["active_n"] == expected["active"] == active["peak"]["before"]["n"]
            and expected["N"] == whole["peak"]["after"]["n"] == whole["peak"]["before"]["n"]
            and days["common"] == days["unchanged"] + days["improved_only"]
            + days["worse_only"] + days["improved_and_worse"]
            and days["common"] == days["after"] - days["added"] == days["before"] - days["dropped"],
            "Incorrect paired denominator or daily changes")
    for cells in (whole, active):
        for m in ("peak", "adjacent_high", "longest_run", "high_same_day", "missed_meals",
                  "long_gaps", "gap_minutes", "fragmented_gaps", "early", "late", "travel_minutes",
                  "building_changes", "campus_changes", "unpopular", "preference_rate", "prep_window_min"):
            row = cells[m]
            require(row["difference"]["n"] == row["before"]["n"] == row["after"]["n"]
                    and row["worse"] == (0 if row["difference"]["n"] else None), "Loss or artificial zero")
    peak, paired = whole["peak"], active["peak"]
    return dict(total=expected["N"], active=expected["active"], before=peak["before"]["p95"],
                after=peak["after"]["p95"], paired_before=paired["before"]["p95"],
                paired_after=paired["after"]["p95"], improved=peak["improved"], worse=peak["worse"],
                adjacent=whole["adjacent_high"]["difference"]["total"],
                travel=whole["travel_minutes"]["difference"]["total"],
                gap=whole["gap_minutes"]["difference"]["total"],
                days={key: value for key, value in days.items() if key not in ("by_metric", "changed")})

def choices(data, initial):
    """Store a single physical certificate when multiple weighting rules tie."""
    before, search, schedules = data["before"], data["search"], data["schedules"]
    require(set(schedules) == {digest(row["open"]) for row in search["winners"].values()}
            and data["pass_95"] is None, "Missing or duplicate physical outcome")
    out = {}
    for key, entry in search["winners"].items():
        oid = digest(entry["open"])
        final = schedules[oid]
        old = before["objectives"][key]
        anchor = final["audit"]
        physical = final["physical"]
        classes, students, faculty = (physical[s] for s in ("sections", "students", "faculty"))
        roles = {r: role_summary(final["roles"][r], before["roles"][r]) for r in method.ROLES}
        edits = classes["different_ids"]
        improved = all(r["active"] and r["after"] < r["before"] and r["paired_after"] < r["paired_before"]
                       for r in roles.values())
        require(oid == digest(final["open"]) == anchor["open"]
                and anchor["assignments"] == before["assignments"] and anchor["outcomes"] == before["outcomes"]
                and anchor["verified"] and final["hard_violations"] == 0
                and final["K"] == initial["K"] and final["N"] == initial["N"]
                and students["complete_gain"] == students["complete_loss"] == 0
                and students["added"] == students["removed"] == classes["opened"] == classes["closed"] == 0
                and faculty["higher"] == faculty["lower"] == 0
                and (entry["index"] == 0) == (edits == 0) == (oid == before["positions"])
                and entry["objective"]["appointment_edits"] == [edits, 1]
                and entry["primary"] is final["primary"] is improved
                and final["pass_95"] is physical["pass_95"] is None, "Mismatched awards, burden or identity")
        first = next((tier for tier in method.TIERS if entry["objective"][tier] != old[tier]), None)
        require((first is not None) == bool(edits) and (first == "primary_miss") == improved,
                "Edited despite a tie or missed the primary objective")
        if first is not None:
            a, b = entry["objective"][first], old[first]
            require(a[0] * b[1] < b[0] * a[1], "Weighted score did not improve")
        out[key] = dict(synthetic=True, plan=oid, K=final["K"], N=final["N"], hard_violations=0, edits=edits,
                        primary=improved, first=first, roles=roles, worst_peak=extremes(final["groups"]),
                        student_changes=students["all"]["unique"], faculty_changes=faculty["changes"]["unique"],
                        different_sections=classes["physical"]["unique"], pass_95=None)
    return out


def rollup(source_row, payload, peak, seconds, failure):
    initial = observed(source_row)
    result = dict(source=initial, status="unresolved", candidates={}, coverage=None, pass_95=None,
                  domain=None, checked=None, exhaustive=False, within_memory=None)
    if failure:
        require(payload is None, "Failure has scored candidates")
    elif initial["blocked"]:
        require(payload is None, "Unavailable baseline has new results")
        result.update(status=initial["blocked"])
    elif payload["search"]["status"] == "unsupported":
        search = payload["search"]
        require(search["winners"] is search["proof"] is None and
                (search["domain"] is None or search["domain"] > method.MAX_DOMAIN),
                "Unsupported domain admitted a plan")
        result.update(status="unsupported", domain=search["domain"])
    else:
        search = payload["search"]
        verify_receipt(search, seconds)
        require(duration(peak) and peak > 0, "Missing peak memory")
        allowed = peak <= 768
        scores = choices(payload, initial)
        result.update(status=search["status"] if allowed else "budget_exceeded",
                      within_memory=allowed, domain=search["domain"], checked=search["proof"]["examined"],
                      coverage=search["proof"]["categories"], candidates=scores if allowed else {},
                      exhaustive=allowed and search["status"] == "complete")
    return result
