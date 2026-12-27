"""Necessary recovery conditions across full initial schedules for a fixed physical outage."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from time import monotonic

from ..campus.audit import _calendar, _expand
from ..campus.protocol import cohort, digest
from ..campus.schema import validate
from . import faculty_cut as cut
from .oracle import require

ID = "coordination-advance-protection-1"
SECONDS = 120


@dataclass(frozen=True)
class Withdrawal:
    cutoff: str
    teachers: tuple[str, ...]
    rooms: tuple[str, ...]

    @classmethod
    def from_event(cls, event):
        require(event["event"] in ("compound", "instructor_absence", "lab_closure")
                and event["level"] in ("light", "medium", "heavy")
                and type(event["minutes"]) is int and not event["minutes"]
                and not event["new_students"] and not event["sections"] and not event["buildings"],
                "Only fixed teaching and room outages are supported")
        require(type(event["teachers"]) is type(event["rooms"]) is list, "Invalid fault resources")
        return cls(event["cutoff"], tuple(event["teachers"]), tuple(event["rooms"]))


def _check(deadline):
    if deadline is not None and monotonic() >= deadline:
        raise TimeoutError("Recovery proof not available in the registered budget")


def reach(doc, fault, deadline=None):
    """All students who could use any appointment touching the unavailable resources."""
    _check(deadline)
    validate(doc)
    require("history" not in doc and all(s.get("status", "scheduled") == "scheduled" and
                not s.get("history_finished") for s in doc["sections"]),
            "Only original physical terms are supported")
    require(date.fromisoformat(fault.cutoff).isoformat() == fault.cutoff and
            doc["calendar"]["first"] <= fault.cutoff <= doc["calendar"]["last"],
            "Invalid term cutoff")
    absent, closed = set(fault.teachers), set(fault.rooms)
    require(len(absent) == len(fault.teachers) and absent <= {t["id"] for t in doc["teachers"]}
            and len(closed) == len(fault.rooms) and closed <= {r["id"] for r in doc["rooms"]}
            and (absent or closed), "Unknown, repeated or missing outage")
    calendar = _calendar(doc["calendar"])
    future = {pattern for pattern, rows in doc["patterns"].items() if
              any(d >= fault.cutoff for d, _, _ in _expand(rows, calendar))}
    risk = {}
    for section in doc["sections"]:
        _check(deadline)
        if any((o["room"] in closed or not absent.isdisjoint(o["teachers"]))
               and o["pattern"] in future for o in section["options"]):
            risk[section["id"]] = section["course"]
    courses = set(risk.values())
    names = {alias for c in doc["courses"] if c["id"] in courses for alias in (c["id"], *c.get("aliases", ()))}
    members = cohort(doc)[0]
    people = set()
    for uid, person in members.items():
        _check(deadline)
        if (any(s in risk for s in person.get("locked_sections", ())) or
                any(not names.isdisjoint(request["courses"]) for request in person.get("requests", ()))):
            people.add(uid)
    _check(deadline)
    return people, dict(N=len(members), U=len(people), people=digest(sorted(people)),
                        sections=sorted(risk), courses=sorted(courses), names=sorted(names))


def ceiling(n, u, loss):
    """If N-A unaffected people remain complete, A-R must be at least loss."""
    require(all(type(x) is int for x in (n, u, loss)) and n > 0 and 0 <= u <= n and 0 <= loss <= n,
            "Invalid original, exposure, or loss count")
    insufficient = u < loss
    defined = u > 0 and not insufficient
    upper = [u - loss, u] if defined else None
    sacrifice = max(0, loss - u // 20) if u else None
    return dict(N=n, L=loss, U=u, K_upper=n-loss, intact_excluded=insufficient,
                recovered_upper=upper[0] if defined else None, fraction_upper=upper,
                excludes_95=(100 * (u - loss) < 95 * u) if defined else None,
                minimum_intact_loss_for_95=sacrifice, pass_95=None)


def derive(doc, outage, *, seconds=SECONDS):
    """No baseline IDs, assignments or numbers recovered are consulted."""
    deadline = monotonic() + seconds
    candidates, coverage = reach(doc, outage, deadline)
    proof = cut.diagnose(doc, absent=outage.teachers, cutoff=outage.cutoff, seconds=deadline - monotonic())
    require(proof["N"] == coverage["N"], "Roster disagreement")
    conditions = {}
    for axis, row in proof["methods"].items():
        floor = row["limits"]["global_loss"]["min_unserved"]
        conditions[axis] = ceiling(proof["N"], coverage["U"], floor)
    _check(deadline)
    return dict(coverage=coverage, conditions=conditions, cut=digest(proof), pass_95=None), candidates, proof
