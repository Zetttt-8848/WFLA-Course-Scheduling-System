"""Finite full initial schedules paired with every valid continuation after withdrawal."""
from itertools import product

from ..campus import fixtures as f
from ..campus.audit import audit
from ..campus.disrupt import impact
from ..campus.protocol import digest
from . import advance as bounds, fresh_audit, new_offerings_audit as original
from .oracle import require


MICRO = ("absence", "mixed", "co_taught", "room", "unrelated", "alternative",
         "alias", "optional", "exchangeable", "sacrifice", "finished", "shared_room")


def miniature(case):
    require(case in MICRO, "Undeclared pre-event check")
    doc = fresh_audit.miniature("safe")
    x, y = doc["sections"]
    x["required"] = y["required"] = False
    doc["teachers"].append(f.staff("T2", ["X", "Y"]))
    teacher, room = ["T0"], []
    if case in ("room", "shared_room"):
        teacher, room = [], ["H0"]
    if case == "mixed":
        room = ["H1"]
    if case == "co_taught":
        x["options"][0]["teachers"].append("T2")
    if case == "unrelated":
        teacher = ["T2"]
    if case == "optional":
        last = doc["students"][-1]
        last["requests"].append(dict(id="extra", courses=["X"], mandatory=False))
        last["max_credits"] = 6
        x["options"][0]["pattern"] = "M2"
        x["options"][0]["capacity"] = doc["rooms"][0]["capacity"] = 3
    if case == "alias":
        doc["courses"][0]["aliases"] = ["ALT"]
        doc["students"][0]["requests"][0]["courses"] = ["ALT"]
    if case == "alternative":
        doc["students"][1]["requests"][0]["courses"] = ["Y", "X"]
        y["options"][0]["capacity"] = 2
    if case in ("room", "exchangeable", "mixed"):
        x["options"].append(f.option("backup", "T1", "H1", "T2", 2))
    if case == "sacrifice":
        x["required"] = True
        x["options"].append(f.option("backup", "M1", "H0", "T1", 2))
    if case == "shared_room":
        y["options"][0].update(room="H0", pattern="M2")
    if case == "finished":
        doc["patterns"]["ended"] = [dict(date="2026-09-07", start="09:00", end="10:00")]
        x["options"][0]["pattern"] = "ended"
    outage = dict(event="compound", level="light", seed=260902, cutoff="2026-09-14",
                  teachers=teacher, rooms=room, sections=[], buildings=[], minutes=0,
                  new_students=[], target_course=None, basis="Synthetic withdrawal", input_hash=digest(doc))
    return doc, outage


def enumerate_plans(doc):
    slots = [[None, *(o["id"] for o in s["options"])] for s in doc["sections"]]
    choice = list(original.people_options(doc))
    version = digest(doc)
    for options, roster in product(product(*slots), product(*choice)):
        active = {s["id"]: oid for s, oid in zip(doc["sections"], options, strict=True) if oid}
        people = {p["id"]: requests for p, requests in zip(doc["students"], roster, strict=True)}
        assignment = dict(input_hash=version, open=active, assignments=people)
        yield assignment, audit(doc, assignment)


def check(name):
    doc, event = miniature(name)
    proof, reachable, _ = bounds.derive(doc, bounds.Withdrawal.from_event(event))
    rows = []
    attempts = 0
    for plan, prior in enumerate_plans(doc):
        attempts += 1
        if not prior["valid"] or prior["K"] != 3:
            continue
        context = impact(doc, plan, dict(event, original_hash=digest(plan)))
        affected = set(context["affected"])
        require(affected <= reachable, "Exposure outside the projected union")
        a = len(affected)
        valid = trials = intact = 0
        best = overall = None
        for _, result in enumerate_plans(context["changed"]):
            trials += 1
            if not result["valid"]:
                continue
            valid += 1
            people = {u for u, s in result["outcomes"].items() if s["complete"]}
            r = len(affected & people)
            newly = 3 - a - (len(people) - r)
            overall = max(len(people), overall or 0)
            if not newly:
                intact += 1
                best = max(r, best or 0)
            for bound in proof["conditions"].values():
                require(len(people) <= bound["K_upper"], "Invalid global upper limit")
                if not newly:
                    require(not bound["intact_excluded"] and r <= a - bound["L"],
                            "Valid protected response contradicts a loss bound")
                    if a:
                        num, den = bound["fraction_upper"]
                        require(r * den <= a * num, "Observed response exceeds universal ceiling")
                if a and 100 * r >= 95 * a:
                    require(newly >= bound["minimum_intact_loss_for_95"], "Unproven loss requirement")
        rows.append(dict(affected=a, continuations=trials, valid=valid, intact=intact, overall=overall,
                         best_recovered=best, applicable=bool(a)))
    require(rows, "The finite exercise lacks a complete valid baseline")
    return dict(name=name, input=digest(doc), attempts=attempts, controls=rows,
                upper=proof["conditions"], pass_95=None)


def exhaustive():
    return [check(name) for name in MICRO]
