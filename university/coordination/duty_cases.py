"""Complete finite checks of teacher relaxations using the unmodified campus verifier."""
from __future__ import annotations

from itertools import product

from ..campus import fixtures as f
from ..campus.audit import audit
from ..campus.horizon import remaining_term
from ..campus.protocol import digest
from . import duty, fresh_audit
from .oracle import require


def sharing(name):
    d = fresh_audit.miniature("safe")
    x, y = d["sections"]
    x["required"] = y["required"] = False
    d["school_id"] = "duties-" + name + ".example"
    if name == "alternative":
        d["students"][0]["requests"][0]["courses"] = ["X", "Y"]
        return d
    if name == "cancellation":
        y["cancelled"] = True
        return d
    y["options"][0]["pattern"] = "M2"
    if name == "history":
        y["options"].append(f.option("replacement", "M2", "H1", "T0", 1))
        d["teachers"][0]["max_sections"] = 1
        assigned = {}
        for p in d["students"]:
            c = p["requests"][0]["courses"][0]
            assigned[p["id"]] = {"R1": [dict(course=c, sections=["S-" + c])]}
        plan = dict(input_hash=digest(d), open=d["published"], assignments=assigned)
        after = remaining_term(d, plan, "2026-09-14")
        after["teachers"][1]["unavailable"] = [f.slot("M", "00:00", "24:00")]
        return after
    y["options"][0]["teachers"] = ["T0", "T1"]
    y["options"][0]["pattern"] = "M1" if name == "collision" else "M2"
    if name != "collision":
        field, value = {"sections": ("max_sections", 1), "term": ("max_minutes", 120),
                        "weekly": ("max_weekly", 60), "daily": ("max_daily", 60)}[name]
        d["teachers"][0][field] = value
    return d


def exercises():
    for name in fresh_audit.TINY:
        yield name, fresh_audit.miniature(name)
    for name in ("alternative", "cancellation", "sections", "term", "weekly", "daily", "collision", "history"):
        yield name, sharing(name)


def complete_domain(doc):
    """Only used on three-person checks containing one section per course component."""
    sections = doc["sections"]
    placements = [[None, *(x["id"] for x in s["options"])] for s in sections]
    plans = []
    for p in doc["students"]:
        request, = p["requests"]
        menus = [{}]
        for c in request["courses"]:
            ids = [s["id"] for s in sections if s["course"] == c]
            menus.append({request["id"]: [dict(course=c, sections=ids)]})
        plans.append(menus)
    initial = digest(doc)
    for chosen, roster in product(product(*placements), product(*plans)):
        timetable = {s["id"]: x for s, x in zip(sections, chosen, strict=True) if x}
        entries = {p["id"]: v for p, v in zip(doc["students"], roster, strict=True)}
        yield dict(input_hash=initial, open=timetable, assignments=entries)


def exhaustive():
    summary = []
    for name, doc in exercises():
        affected = {x["id"] for x in doc["students"]}
        damaged = {x["id"] for x in doc["sections"]}
        proof = duty.upper(doc, affected, damaged)
        upper = proof["layers"][duty.LAYER[-1]]["affected_upper"]
        needs = duty.unavoidable(doc, affected, damaged)
        count = valid = 0
        best = -1
        for plan in complete_domain(doc):
            count += 1
            score = audit(doc, plan)
            if not score["valid"]:
                continue
            valid += 1
            require(score["K"] <= upper, "An actual roster exceeds the teaching ceiling")
            for uid, row in score["outcomes"].items():
                require(not row["complete"] or needs[uid] <= set(row["sections"]),
                        "A complete student avoided a supposedly necessary section")
            best = max(best, score["K"])
        require(valid and best >= 0, "Missing raw miniature")
        summary.append(dict(name=name, candidates=count, valid=valid, K=best,
                            layers=[proof["layers"][key]["affected_upper"] for key in duty.LAYER],
                            min_extra=proof["min_extra_duties"], pass_95=None))
    return summary
