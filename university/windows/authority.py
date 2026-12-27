"""Separate authorization study for original time windows, room and instructor pools."""
from __future__ import annotations

from copy import deepcopy
from dataclasses import asdict, dataclass
from itertools import product
from time import monotonic_ns

from ..campus.audit import audit
from ..campus.disrupt import impact
from ..campus.metrics import measure
from ..campus.protocol import SPEC, digest
from ..campus.schema import check
from ..confirmation.trial import bind
from ..relief.inputs import Arm, extra, published
from ..relief.outcomes import comparison

POLICIES = tuple(product(("home","west"), ("published","separated")))


@dataclass(frozen=True)
class Policy:
    rooms: str
    start: str
    unit: str
    late_pair: bool

    def record(self):
        return asdict(self)

    @property
    def key(self):
        return self.rooms, self.start

    @property
    def name(self):
        return f"{self.rooms}/{self.start}/{self.unit}/" + ("pair" if self.late_pair else "original")

    @property
    def control(self):
        return self.unit + ("/pair/10" if self.late_pair else "/original/0")


def policies(recipes):
    for rooms, calendar in POLICIES:
        for unit in recipes:
            yield Policy(rooms, calendar, unit, False)
        for unit, event in recipes.items():
            if event["new_students"]:
                yield Policy(rooms, calendar, unit, True)


def authorize(document, normal, policy):
    """Append explicit placement alternatives. No original option is replaced or edited."""
    rooms, calendar = policy
    check(policy in POLICIES, "Unknown policy")
    doc, plan = deepcopy(document), deepcopy(normal)
    for sec in doc["sections"]:
        sid = sec["id"]
        source, = (x for x in sec["options"] if x["id"] == normal["open"][sid])
        check(source["room"] == sid and source["capacity"] == 10 and len(source["teachers"]) == 1
              and sec["component"] in ("LEC", "LAB"), "Unexpected base appointment")
        spare = "hall-spare" if sec["component"] == "LEC" else "lab-spare"
        for place, room, times in (("home",sid,("T1","W1")),
                                   ("west",spare,("M1","M2","M3") if rooms == "west" else ())):
            for clock in times:
                for label, faculty in (("primary",source["teachers"]), ("backup",["reserve"])):
                    sec["options"].append(dict(id=f"allow-{place}-{label}-{clock}", room=room,
                                               pattern=clock, teachers=list(faculty), capacity=source["capacity"]))
        if calendar == "separated" and sec["component"] == "LAB":
            plan["open"][sid] = "allow-home-primary-T1"
    doc["published"] = plan["open"].copy()
    verify_rights(document, normal, doc, plan, policy)
    plan["input_hash"] = digest(doc)
    return doc, plan


def verify_rights(before, original, after, plan, policy):
    rooms, calendar = policy
    check(before["published"] == original["open"] and after["published"] == plan["open"],
          "Published clocks differ from the opening")
    untouched = before.keys() - {"sections","published"}
    check(before.keys() == after.keys() and all(before[k] == after[k] for k in untouched),
          "Unauthorized resource or request change")
    check(set(plan) == set(original) and plan["assignments"] == original["assignments"] and
          set(plan["open"]) == set(original["open"]), "Unauthorized baseline change")
    for left, right in zip(before["sections"], after["sections"], strict=True):
        n = len(left["options"])
        check(left == dict(right, options=right["options"][:n]), "Original offer was edited")
        sid = left["id"]
        picked, = (x for x in right["options"] if x["id"] == plan["open"][sid])
        seed, = (x for x in left["options"] if x["id"] == original["open"][sid])
        person, = seed["teachers"]
        target = "T1" if calendar == "separated" and left["component"] == "LAB" else seed["pattern"]
        check(picked["room"] == seed["room"] == sid and picked["teachers"] == [person]
              and picked["pattern"] == target, "Baseline mismatch")
        expected = set(product([sid], ["T1","W1"], [person,"reserve"]))
        if rooms == "west":
            compatible = {"LEC":"hall-spare","LAB":"lab-spare"}[left["component"]]
            expected.update(product([compatible], ["M1","M2","M3"], [person,"reserve"]))
        for item in right["options"][n:]:
            check(set(item) == {"id","pattern","teachers","capacity","room"} and
                  item["capacity"] == seed["capacity"] and len(item["teachers"]) == 1, "Changed seat rule")
            key = item["room"], item["pattern"], item["teachers"][0]
            check(key in expected, "Unexpected room, teacher or clock")
            expected.remove(key)
        check(not expected, "Incomplete rights")


def baselines():
    started = monotonic_ns()
    doc, normal, recipes = published()
    base = audit(doc,normal)
    check(base["valid"] and base["K"] == base["N"] == 100, "Unknown original population")
    ref = measure(doc,base)
    prepared, public = {}, {}
    for key in POLICIES:
        first, plan = authorize(doc,normal,key)
        result = audit(first, plan)
        check(result["valid"] and result["K"] == result["N"] == 100 and
              result["hard_violations"] == 0 and result["teachers_used"] == 10, "Invalid prospective timetable")
        changes = {sid for sid, opt in plan["open"].items() if normal["open"].get(sid) != opt}
        moved = [u for u, row in base["outcomes"].items() if changes.intersection(row["sections"])]
        current = measure(first,result)
        comparison_report = comparison(ref,current)
        for who in ("student","instructor"):
            moves = comparison_report[who]["matched"]
            check(moves["class_minutes"]["higher"] == moves["class_minutes"]["lower"] == 0,
                  "Contact time changed")
        prepared[key] = first,plan
        public["/".join(key)] = dict(opening=plan, input_hash=digest(first), audit=digest(result),
                                     changed=sorted(changes), touched=sorted(moved), welfare=comparison_report,
                                     calendar=first["calendar"], first_day=first["calendar"]["first"])
    return prepared, recipes, dict(initial=public, preparation_ns=monotonic_ns()-started)


def incident(prepared, recipes, policy):
    doc, initial = prepared[policy.key]
    original = deepcopy(doc)
    recipe = recipes[policy.unit]
    if policy.late_pair:
        check(recipe["new_students"], "Unexpected late authorization")
        extra(original, recipe, Arm(policy.unit, "pair", 10))
    plan = dict(initial,input_hash=digest(original))
    event = bind(original, plan, recipe)
    state = impact(original,plan,event)
    cap = SPEC["levels"].get(recipe["level"], {"max_changed_share":1})["max_changed_share"]
    state.update(event=event, normal=plan, original=original, policy=policy,
                 ceiling=len(initial["open"]) * round(cap * 100) // 100)
    history = state["changed"]["history"]["delivered"]
    check(set(history) == set(initial["open"]) and all(
        rec["delivered"] == rec["outstanding"] == 60 and rec["option"] == initial["open"][key]
        for key, rec in history.items()), "Changed teaching history")
    check(len(state["changed"]["students"]) == 100 + len(recipe["new_students"])
          and len(state["intact"] | state["affected"]) == 100, "Population mismatch")
    return state
