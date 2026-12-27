"""Independent three-person checks for prospective limits."""
from itertools import product

from ..campus.audit import audit
from ..campus.protocol import digest
from . import duty_cases, duty_expansion
from .oracle import require


def example():
    doc = duty_cases.sharing("history")
    doc["teachers"][0].update(max_minutes=120, max_daily=120, max_weekly=60)
    doc["teachers"][1].update(max_sections=1, max_daily=120, max_weekly=60)
    entries = {}
    for p in doc["students"]:
        course = p["requests"][0]["courses"][0]
        entries[p["id"]] = {"R1": [dict(course=course, sections=["S-" + course])]}
    prior = dict(open=doc["published"], assignments=entries)
    return doc, prior, {"P2"}, {"S-Y"}


def miniature():
    doc, prior, affected, damaged = example()
    budgets = list(product((0, 1), (0, 59, 60), (0, 59, 60)))
    result, _ = duty_expansion.explore(doc, prior, affected, damaged, 1, budgets=budgets)
    checked = valid = 0
    enough = []
    for (sections, term, weekly), cell in zip(budgets, result["cells"], strict=True):
        # Construct these independent raw limits directly without the permission calculator.
        altered = dict(doc, teachers=[
            dict(doc["teachers"][0], max_sections=1 + sections, max_minutes=120 + term, max_weekly=60 + weekly),
            doc["teachers"][1]])
        maximum = -1
        for oid, enrolled in product((None, "safe", "replacement"), (False, True)):
            opened = {"S-X": "only"}
            if oid is not None:
                opened["S-Y"] = oid
            roster = prior["assignments"].copy()
            if not enrolled:
                roster["P2"] = {}
            proposal = dict(input_hash=digest(altered), open=opened, assignments=roster)
            verified = audit(altered, proposal, affected=affected)
            checked += 1
            if verified["valid"]:
                valid += 1
                maximum = max(maximum, verified["K"])
        require(maximum == cell["K"] == cell["overall_upper"], "Raw audit and permission calculation differ")
        if maximum == 3:
            enough.append([sections, term, weekly])
    require(enough == [[1, 60, 60]], "Missing the three simultaneous thresholds")
    return dict(checked=checked, valid=valid, budgets=len(budgets), sufficient=enough, pass_95=None)
