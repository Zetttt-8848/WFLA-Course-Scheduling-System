"""Small exhaustive references. Do not call the academic flow compiler."""
from __future__ import annotations

from fractions import Fraction
from itertools import product

from ..campus.audit import audit
from ..campus.disrupt import design, impact
from ..campus.protocol import digest
from ..campus.schema import Invalid
from .fixtures import tiny, unequal
from .runner import execute, repair


def require(test, reason):
    if not test:
        raise Invalid(reason)


def objective(review, upper):
    raw, loss, total, below = [], [], 0, 0
    for g in review["groups"]:
        n, k = g["N"], g["K"]
        target = (95 * n + 99) // 100
        cap = min(upper(g), target)
        raw.append(Fraction(k, n))
        loss.append(Fraction(max(0, cap - k), n))
        total += max(0, cap - k)
        below += k < target
    return -review["K"], -min(raw), max(loss), total, below


def _serialize(cost):
    return [[x.numerator, x.denominator] if isinstance(x, Fraction) else x for x in cost]


def check_groups(a, b, seats):
    """Enumerate all 2^(a+b+1) awards, including impossible assignments."""
    d = unequal((a, b), seats, 1)
    n = a + b + 1
    best = None
    feasible = 0
    for bits in product((0, 1), repeat=n):
        k = sum(bits)
        if k > seats or bits[-1]:
            continue
        feasible += 1
        x, y = sum(bits[:a]), sum(bits[a:-1])
        # Campus, discipline, year1 and year2, major0/1/blocked, and
        # their three intersections with year. The last student is blocked.
        rows = [(n, n - 1, k)] * 2 + [(n - 1, n - 1, k), (1, 0, 0)]
        rows += [(a, a, x), (b, b, y), (1, 0, 0)] * 2
        missed = [max(0, min(h, (95 * size + 99) // 100) - covered)
                  for size, h, covered in rows]
        candidate = (-k, -min(Fraction(c, size) for size, h, c in rows),
                     max(Fraction(m, row[0]) for m, row in zip(missed, rows, strict=True)),
                     sum(missed), sum(100 * c < 95 * size for size, h, c in rows))
        best = candidate if best is None else min(best, candidate)
    run = execute(d)
    review = run["audit"]
    require(run["solver"]["complete_search"] and review and review["valid"], "Missing exact result")
    equity = run["summary"]["equity"]
    actual = (-review["K"], -Fraction(*equity["worst"]),
              Fraction(*equity["largest_capped_shortfall"]), equity["capped_shortfall_sum"],
              equity["groups_below"])
    require(actual == best, f"Different assignment objective in case {(a, b, seats)}")
    return dict(sizes=[a, b, 1], seats=seats, alternatives=2 ** n, feasible=feasible,
                objective=_serialize(best), witness=digest(run["solver"]["plan"]))


def check_joint(disrupted=False):
    """Exhaust every opening, component option and student award subset.

    Feasibility comes from the independent raw auditor. For this fixture,
    each valid award is exactly one linked LEC + LAB. There are no partial
    packages. Every student in an incident starts complete and is affected.
    """
    original, plan = tiny()
    if disrupted:
        event = design(original, plan, "instructor_absence", "medium")
        context = impact(original, plan, event)
        doc = context["changed"]
        affected = context["affected"]
        require(len(affected) == 3, "Unexpected incident scope")
    else:
        doc, affected = original, set()
    ids = [p["id"] for p in doc["students"]]
    options = [[None, *(o["id"] for o in s["options"])] for s in doc["sections"]]
    valid = []
    total = 0
    for placed, bits in product(product(*options), product((0, 1), repeat=len(ids))):
        total += 1
        assignments = {uid: plan["assignments"][uid] if on else {}
                       for uid, on in zip(ids, bits, strict=True)}
        opened = {s["id"]: v for s, v in zip(doc["sections"], placed, strict=True) if v}
        trial = dict(input_hash=digest(doc), open=opened, assignments=assignments)
        review = audit(doc, trial, affected=affected)
        if review["valid"]:
            valid.append((review, trial))
    require(bool(valid), "No valid reference assignment")
    # The students have identical individual permissions. At least one
    # completion demonstrates a possible bundle for all three separately.
    possible = any(r["K"] for r, _ in valid)

    def rank(pair):
        r, trial = pair
        k, floor, max_loss, loss, missed = objective(r, lambda g: g["N"] if possible else 0)
        edits = sum(trial["open"].get(s) != o for s, o in plan["open"].items())
        changes = sum(trial["assignments"][u] != plan["assignments"][u] for u in ids)
        seats = sum(o["capacity"] for s in doc["sections"] for o in s["options"]
                    if trial["open"].get(s["id"]) == o["id"])
        repair_cost = (edits, changes) if disrupted else ()
        return (k, *repair_cost, floor, max_loss, loss, missed, len(trial["open"]), seats)

    expected = min(map(rank, valid))
    run = (repair(original, plan, event, strategies=["global"])["methods"]["global"]
           if disrupted else execute(doc))
    require(run["solver"]["complete_search"] and run["audit"]["valid"], "Joint search incomplete")
    actual = rank((run["audit"], run["solver"]["plan"]))
    require(expected == actual, "Different joint allocation or disturbance optimum")
    return dict(disrupted=disrupted, alternatives=total, feasible=len(valid),
                objective=_serialize(expected), witness=digest(run["solver"]["plan"]))


def exhaustive():
    return dict(synthetic=True, pass_95=None,
                groups=[check_groups(*args) for args in product(range(1, 4), range(1, 4), range(1, 6))],
                joint=[check_joint(False), check_joint(True)])
