"""Bounds for unchanged old placements only. Keep ordered people, zero cells and all prior omissions."""

from __future__ import annotations

from collections import Counter
from itertools import combinations

from ....policies import austin_cs312, austin_events
from ..assessments import audit as selected
from ..assessments.catalog import INDEX, LECTURES
from ..exam_audit import audit as finals
from ..events import release
from . import BASE, EVENT_MODES, SCREENS, VERSION, digest, read, require

BASELINE = "401c68d83465c8c0d9ab23851c51e4d9f498d9cab18b0038e18749eb21afa00f"


def interval(clear, conflict, k):
    require(all(type(x) is int and x >= 0 for x in (clear, conflict, k))
            and clear + conflict <= k, "Invalid interval")
    return dict(clear=clear, pending=k-clear-conflict, conflict=conflict, upper=k-conflict)


def at_least_95(result, n):
    require(type(n) is int and n > 0, "Missing original demand")
    if 100*result["upper"] < 95*n:
        return "below"
    return "clear" if 100*result["clear"] >= 95*n else "pending"


def event_floor():
    # The old timetables have no confirmed meeting displacement for these six UGS selections.
    # In this sensitivity only, a *new* disjoint session must fit the old outside-hours ceiling.
    windows = tuple(austin_events.series())
    require(len(windows) == 4 and all(w["available"] is w["allocation"] is None for w in windows),
            "Changed event evidence")
    costs = [sum(int(x < 540 or x >= 1020)
                 for x in range(selected.minutes(w["start"]), selected.minutes(w["end"]))) for w in windows]
    require(min(costs) > 0, "Evening impossibility argument no longer applies")
    return min(costs)


def paired(a, b):
    if a["date"] != b["date"]:
        return None
    first, last = sorted((a, b), key=lambda c: c["start"])
    return selected.minutes(last["start"]) - selected.minutes(first["end"])


def screen(points, optional, duty):
    """Classify only the reported primary finals. Exact contact, if any, is checked as half-open."""
    require(len(points) == 3 and points[0] is not None and duty in LECTURES, "Invalid principal inputs")
    known = [point for point in points if point]
    gaps = [gap for a, b in combinations(known, 2) if (gap := paired(a, b)) is not None]
    certain = any(gap < 0 for gap in gaps)
    close = any(0 <= gap <= 30 for gap in gaps)
    retake = any((gap := paired(a, optional)) is not None and gap < 0 for a in known)
    risks = {"principal": certain, "retake": certain or retake, "spacing": certain or close,
             "combined": certain or close or retake, "all_duties": certain}
    risks.update({label: certain or duty in flags for label, flags in EVENT_MODES.items()})
    # No independent assignment of the CH 104M lab subgroup is available for this frozen population.
    # Access to the UGS lecture or its alternatives is also unconfirmed. Keep all such cases pending.
    return {mode: ("conflict" if risk else "clear" if len(known) == 3 and mode in SCREENS[:4] else "pending")
            for mode, risk in risks.items()}


def paired_bounds(old, later, row, slots, known, optional):
    existing = old["stages"]["residual"]["witness"]
    k, n = existing["K"], existing["N"]
    require((old["N"], old["q"], k) == (row["N"], row["q"], row["served"]), "Position count changed")
    buckets = {label: Counter() for label in SCREENS}
    missing = Counter()
    for m, i in existing["blocks"]:
        if i is None:
            continue
        keys = later["cert"]["routes"][i]["keys"]
        lecture = INDEX[slots[keys[-1]]][3]
        lab = INDEX[slots[keys[4]]][2]
        require(lab in {"in_class", "absent"}, "Review changed lab evidence")
        points = [known[u][1] if u in known else None for u in (keys[0], keys[2], keys[3])]
        missing["neither_clock" if not points[1] and not points[2] else
                "calculus_only_missing" if not points[1] else
                "biology_only_missing" if not points[2] else "complete"] += m
        for mode, value in screen(points, optional, lecture).items():
            buckets[mode][value] += m
    bounds = {}
    for mode, values in buckets.items():
        require(sum(values.values()) == k, "Lost a placement")
        bounds[mode] = interval(values["clear"], values["conflict"], k)
    duty = {v: row[v] for v in LECTURES}
    return dict(key=later["key"], q=old["q"], N=n, K=k, earlier_unserved=n-k, bounds=bounds,
                missing={name: missing[name] for name in ("neither_clock", "calculus_only_missing",
                                                          "biology_only_missing", "complete")},
                lecture=duty, lab_no_link=row["absent"], lab_window=row["in_class"],
                chemistry_contradiction=row["contradiction"], chemistry_replacement=row["replacement"],
                earlier_conditional_threshold=100*k >= 95*n, pass_95=None, evidence_type="public_simulation")


def bridge():
    sources = selected.load()
    slots = selected.index(sources)
    _, known = finals.indices(finals.load())
    analysis = selected.inspect(sources)
    optional, = [r for r in austin_cs312.exams(include_retakes=True) if r["optional_retake"] and r["exam"] == 3]
    stationary = [(cell, panel) for panel in release.load() for cell in panel["cells"]]
    require(len(stationary) == 216 and event_floor() == 60, "Unexpected grid or outside-hour cost")
    return [(paired_bounds(cell, p, row, slots, known, optional), row)
            for (cell, p), row in zip(stationary, analysis["grid"], strict=True)]


def create():
    pairs = bridge()
    from .verify import independent
    independent(pairs)
    return dict(study=VERSION, parent=read(release.ARCHIVE)["sha256"], index=selected.FINGERPRINT,
                evidence_type="public_simulation", pass_95=None, cases=[row for row, prior in pairs])


def check():
    expected = read(BASE / "bounds.json")
    require(digest(expected) == BASELINE and create() == expected, "Public fixed-allocation bounds differ")
    return expected["cases"]
