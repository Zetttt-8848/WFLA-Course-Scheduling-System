"""Finite controls check every physical clock choice independent of the table search."""
from itertools import product

from ..campus import fixtures as f, metrics
from ..campus.audit import audit
from ..campus.protocol import digest
from ..campus.schema import Invalid
from . import protected_clocks as solver, protected_clocks_audit as checks
from .oracle import require

MICRO = ("early", "locked", "single_move_blocked", "room_chain", "teacher_window",
         "student_absence", "change_date", "change_duration", "change_room", "change_capacity",
         "unchanged_peak", "travel", "adjacency", "long_break", "meal")


def miniature(name):
    require(name in MICRO, "Unknown micro system")
    single = name in ("unchanged_peak", "travel", "adjacency", "long_break", "meal")
    doc = f.system("protected-" + name, 1 if single else 2)
    doc["patterns"].update({
        "early": [f.slot("M", "08:00", "09:00")], "short": [f.slot("M", "09:00", "09:30")],
        "middle": [f.slot("M", "10:30", "11:30")], "noon": [f.slot("M", "12:00", "13:00")],
        "meal": [f.slot("M", "11:30", "13:45")], "meal-alt": [f.slot("M", "10:30", "12:45")],
    })
    x = f.section("X", "X", [f.option("old", "early", "A", "TX", 1),
                              f.option("new", "M1", "A", "TX", 1)], intensity=4)
    y = f.section("Y", "Y", [f.option("old", "M1", "B", "TY", 1)], intensity=4)
    doc.update(sections=[x, y], courses=[f.course("X"), f.course("Y")],
               rooms=[f.building("A", 2), f.building("B", 2)],
               teachers=[f.staff("TX", ["X", "Y", "Z"]), f.staff("TY", ["Y"])],
               students=[f.person("P", ["X", "Y"])] if single else
                        [f.person("P", ["X"]), f.person("Q", ["Y"])])
    old, new = x["options"]
    other = y["options"][0]
    if name == "locked":
        x["locked"] = "old"
    elif name in ("room_chain", "single_move_blocked"):
        other["room"] = "A"
        if name == "room_chain":
            y["options"].append(f.option("new", "M2", "A", "TY", 1))
    elif name == "teacher_window":
        doc["teachers"][0]["available"] = [f.slot("M", "08:00", "12:00")]
    elif name == "student_absence":
        doc["students"][0]["unavailable"] = [f.slot("M", "09:00", "10:00")]
    elif name == "change_date":
        new["pattern"] = "T1"
    elif name == "change_duration":
        new["pattern"] = "short"
    elif name == "change_room":
        other["pattern"] = "M2"
        new["room"] = "B"
    elif name == "change_capacity":
        new["capacity"] = 2
    elif name == "unchanged_peak":
        old["pattern"], new["pattern"], other["pattern"] = "M1", "early", "M2"
    elif name == "travel":
        other["pattern"] = "middle"
        doc["rooms"][1]["building"] = "South"
        doc["travel"] = {"Centre": {"South": 45}, "South": {"Centre": 0}}
    elif name == "long_break":
        other["pattern"] = "M3"
    elif name == "adjacency":
        doc["courses"].append(f.course("Z"))
        doc["students"] = [f.person("P", ["X", "Y", "Z"])]
        old["pattern"] = "M1"
        x["options"] = [old]
        other.update(pattern="M2", teachers=["TX"])
        y["options"].append(f.option("new", "middle", "B", "TX", 1))
        doc["sections"].append(f.section("Z", "Z", [f.option("old", "noon", "A", "TX", 1)], intensity=2))
    elif name == "meal":
        old["pattern"], new["pattern"] = "meal-alt", "meal"
        other["pattern"] = "early"
    assignments = {p["id"]: {r["id"]: [dict(course=r["courses"][0], sections=r["courses"])]
                             for r in p["requests"]} for p in doc["students"]}
    return doc, dict(input_hash=digest(doc), assignments=assignments,
                     open={s["id"]: "old" for s in doc["sections"]})


def enumerate_all(doc, source, original, before):
    """Try all raw appointments. Use no optimizer, decomposition or clock tables."""
    options = [[o["id"] for o in s["options"]] for s in doc["sections"]]
    best = None
    trials = valid = permitted = 0
    preferences = [(p, original["outcomes"][p["id"]]["sections"]) for p in doc["students"]]
    preferences.extend((t, original["taught"][t["id"]]) for t in doc["teachers"])
    for row in product(*options):
        trials += 1
        positions = {s["id"]: v for s, v in zip(doc["sections"], row, strict=True)}
        plan = dict(source, open=positions)
        replay = audit(doc, plan)
        if not replay["valid"]:
            continue
        valid += 1
        edited = {k for k in positions if positions[k] != source["open"][k]}
        if any((p.get("unavailable") or "available" in p) and not edited.isdisjoint(ids)
               for p, ids in preferences):
            continue
        after = metrics.measure(doc, replay, daily=True)
        try:
            checks.inspect(doc, source, plan, original, replay)
            checks.changes(before, after)
        except Invalid:
            continue
        permitted += 1
        score = (*checks.delta(before, after).values(), len(edited))
        if best is None or score < best:
            best = score
    require(best is not None, "No valid starting schedule")
    return dict(trials=trials, hard_valid=valid, protected=permitted, minimum=list(best))


def verify_case(name):
    doc, source = miniature(name)
    initial = audit(doc, source)
    require(initial["valid"] and initial["K"] == initial["N"], "Invalid source for " + name)
    before = metrics.measure(doc, initial, daily=True)
    exhaustive = enumerate_all(doc, source, initial, before)
    plan, certificate, _ = solver.solve(doc, source, initial)
    report, _ = checks.evaluate(doc, source, initial, before, plan, certificate)
    require(not certificate["restricted"] and list(certificate["delta"].values()) == exhaustive["minimum"],
            "Independent finite clock optimum differs")
    return dict(name=name, **exhaustive, selected=plan["open"], solution=digest(report),
                delta=certificate["delta"], pass_95=None)


def exhaustive():
    return [verify_case(name) for name in MICRO]
