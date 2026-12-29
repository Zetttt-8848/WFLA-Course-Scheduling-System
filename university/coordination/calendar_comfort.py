"""Enumerate fixed enrollments with protected individual burdens in small offer networks."""
from __future__ import annotations

from collections import Counter
from fractions import Fraction
from itertools import product
from math import prod
from time import monotonic

from ..campus import choices, metrics, rest
from ..campus.audit import audit
from ..campus.protocol import digest
from .oracle import require

ID = "coordination-calendar-comfort-1"
ROLES = ("student", "instructor")
WEIGHTS = {"equal": (1, 1), "student": (2, 1), "instructor": (1, 2)}
MAX_DOMAIN = 65536
ADDITIONAL = ("gap_minutes", "high_same_day", "prep_variety", "homework_minutes",
              "grading_minutes", "prep_minutes", "async_minutes")
TARGETS = ("peak", "adjacent_high", "high_same_day", "longest_run", "missed_meals",
           "early", "late", "long_gaps", "gap_minutes", "travel_minutes", "unpopular")
TIERS = ("primary_miss", "peak_p95_all", "peak_p95_active", *TARGETS, "appointment_edits")
BUCKETS = ("teaching_count", "teaching_contact", "student_contact", "hard",
           "personal_loss", "protected")


def protected(before, after):
    """Require the existing personal protections, including preservation of unknown fields."""
    if next(rest.losses(before, after), None):
        return False
    for role in ROLES:
        old, new = before[role], after[role]
        require(old["active_ids"] == new["active_ids"], "Changed active students or faculty")
        for uid, x in old["people"].items():
            y = new["people"][uid]
            if x["pace"] not in ("compact", "spread") and x["days"] != y["days"]:
                return False
            for field in (*ADDITIONAL, *rest.FLOORED):
                if (x[field] is None) != (y[field] is None):
                    return False
                if field in ADDITIONAL and x[field] is not None and y[field] > x[field]:
                    return False
    return True


def staff_work(doc, review):
    """Keep known effort visible when a missing component makes an entire total unknown.

    Student homework cannot move between people because membership is fixed. An
    instructor can exchange duties. Distinguish sections with a known term total,
    a dated subtotal only, and no information. Never add a dated subset twice.
    """
    sections = {s["id"]: s for s in doc["sections"]}
    result = {}
    for teacher, duties in review["taught"].items():
        for key in ("prep_minutes", "grading_minutes"):
            terms = dates = subtotal = 0
            for sid in duties:
                s = sections[sid]
                if key in s:
                    terms += 1
                    subtotal += s[key]
                else:
                    parts = [d[key] for d in s.get("dated_work", ()) if key in d]
                    if parts:
                        dates += 1
                        subtotal += sum(parts)
            result[teacher, key] = ((terms, dates), subtotal if terms + dates else None)
    return result


def measured_work_ok(before, after):
    require(before.keys() == after.keys(), "Different staffing ledgers")
    return all(before[key][0] == x[0] and (x[1] is None or before[key][1] >= x[1])
               for key, x in after.items())


def role_vector(group):
    answer = [group[part]["peak"]["p95"] for part in ("all", "active")]
    for key in TARGETS:
        cell = group["all"][key]
        require(cell["n"] == len(group["people"]), "Incomplete objective metric")
        answer.append(Fraction(cell["total"], cell["n"]) if cell["n"] else None)
    return answer


def objectives(candidate, primary, changes):
    """A 2:1 label weights the per-role mean twice, regardless of roster sizes."""
    a, b = (role_vector(candidate[k]) for k in ROLES)
    results = {}
    for name, (p, q) in WEIGHTS.items():
        values = []
        for x, y in zip(a, b, strict=True):
            # Exclude both sides from a joint tier when either population is absent.
            values.append(None if x is None or y is None else p * x + q * y)
        results[name] = (int(not primary), *values, changes)
    return results


def encoded(row):
    return {key: None if value is None else [value.numerator, value.denominator]
            for key, value in zip(TIERS, row, strict=True)}


def domains(doc, plan):
    if "history" in doc or "seat_expansion" in doc:
        return None
    sections = {s["id"]: s for s in doc["sections"]}
    values = {}
    for sid in sorted(plan["open"]):
        row, old = sections[sid], plan["open"][sid]
        if row.get("status", "scheduled") != "scheduled":
            return None
        chosen, = [x for x in row["options"] if x["id"] == old]
        options = [o for o in row["options"] if o["capacity"] == chosen["capacity"] and
                   row.get("locked") in (None, o["id"])]
        require(chosen in options, "Source conflicts with a hard lock")
        values[sid] = sorted(options, key=lambda o: (o["id"] != old, o["id"]))
    return values


def _contact(doc, menus):
    cache = {}
    calendar = {"breaks": [], "windows": [], "overrides": [], "subterms": [], **doc["calendar"]}
    for row in menus.values():
        for option in row:
            code = option["pattern"]
            if code in cache:
                continue
            meetings = [choices.minute(s["end"]) - choices.minute(s["start"])
                        for s in doc["patterns"][code] for _ in choices.occurrence(s, calendar)]
            cache[code] = len(meetings), sum(meetings)
    return cache


def _targets(review):
    def totals(ids):
        times = [(b - a) for sid in ids for _, a, b, *_ in review["events"][sid]]
        return len(times), sum(times)
    people = {tuple(sorted(row["sections"])) for row in review["outcomes"].values()}
    return (Counter({k: len(ids) for k, ids in review["taught"].items()}),
            {t: totals(ids) for t, ids in review["taught"].items() if ids},
            {ids: totals(ids) for ids in people})


def _bound(combo, clock, goals):
    count, staff, people = goals
    actual = Counter(t for choice in combo.values() for t in choice["teachers"])
    if actual != count:
        return "teaching_count"
    contact = {k: [0, 0] for k in staff}
    minutes = {}
    for key, option in combo.items():
        pair = minutes[key] = clock[option["pattern"]]
        for t in option["teachers"]:
            contact[t][0] += pair[0]
            contact[t][1] += pair[1]
    if any(tuple(contact[t]) != expected for t, expected in staff.items()):
        return "teaching_contact"
    for locations, required in people.items():
        if any(sum(minutes[s][i] for s in locations) != required[i] for i in (0, 1)):
            return "student_contact"
    return None


def digest_log(labels):
    return dict(categories={k: labels.count(k) for k in BUCKETS}, examined=len(labels), decisions=digest(labels))


def solve(doc, plan, reference, loads, *, seconds, clock=monotonic):
    """An unchanged incumbent is retained even when proposal construction times out."""
    start = clock()
    require(seconds >= 0, "Negative budget")
    if plan is None:
        return dict(status="missing", proof=None, winners=None, elapsed_s=clock() - start)
    require(reference["valid"] and plan["input_hash"] == digest(doc), "Invalid initial schedule")
    menus = domains(doc, plan)
    count = prod(map(len, menus.values())) if menus is not None else None
    if menus is None or count > MAX_DOMAIN:
        return dict(status="unsupported", proof=None, domain=count, winners=None, elapsed_s=clock() - start)
    dates, needs = _contact(doc, menus), _targets(reference)
    initial_work = staff_work(doc, reference)
    best = objectives(loads, False, 0)
    winners = {name: dict(open=plan["open"], objective=encoded(value), primary=False, index=0)
               for name, value in best.items()}
    labels = []
    accepted = dict.fromkeys(WEIGHTS, 0)
    strict = 0
    limit = start + seconds
    for i, row in enumerate(product(*menus.values())):
        if clock() >= limit:
            break
        combo = dict(zip(menus, row, strict=True))
        stage = _bound(combo, dates, needs)
        offer = scores = None
        if stage is None:
            offer = {sid: choice["id"] for sid, choice in combo.items()}
            measured = audit(doc, dict(plan, open=offer))
            if not measured["valid"]:
                stage = "hard"
            else:
                require(measured["outcomes"] == reference["outcomes"] and
                        measured["occupancy"] == reference["occupancy"], "Changed registration")
                current = metrics.measure(doc, measured, daily=True)
                if not protected(loads, current) or not measured_work_ok(initial_work, staff_work(doc, measured)):
                    stage = "personal_loss"
                else:
                    stage = "protected"
                    primary = metrics.comparison(reference, measured, loads, current)["both_primary_improved"]
                    changes = sum(value != plan["open"][sid] for sid, value in offer.items())
                    scores = objectives(current, primary, changes)
        checked = clock()
        if checked >= limit:
            break
        labels.append(stage)
        if scores is not None:
            strict += primary
            for name, value in scores.items():
                if value < best[name]:
                    best[name] = value
                    accepted[name] = checked - start
                    winners[name] = dict(open=offer, objective=encoded(value), primary=primary, index=i)
    require(not labels or labels[0] == "protected", "The original schedule was excluded")
    proof = dict(digest_log(labels), primary=strict)
    elapsed = clock() - start
    status = "complete" if len(labels) == count and elapsed <= seconds else "timeout"
    return dict(status=status, domain=count, proof=proof, winners=winners, admitted_s=accepted, elapsed_s=elapsed)
