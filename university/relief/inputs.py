"""Freeze demand, published history and operational resources before considering any repair."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import asdict, dataclass
from datetime import date, timedelta
from itertools import combinations
import json
from pathlib import Path

from ..campus.disrupt import impact
from ..campus.protocol import SPEC, digest
from ..campus.schema import check
from ..confirmation import publication
from ..confirmation.trial import bind


HERE = Path(__file__).parent
PROTOCOL = publication.HERE / "frontier.json"
NAMES = {"LEC": "late-lecture", "LAB": "late-laboratory"}
STARTS = ("M1", "M2", "T1", "W1")


@dataclass(frozen=True)
class Arm:
    unit: str
    treatment: str = "original"
    capacity: int = 0

    @property
    def name(self):
        return f"{self.unit}/{self.treatment}/{self.capacity}"

    def record(self):
        return asdict(self)


def published():
    bundle, _ = publication.contents()
    rules = json.loads(PROTOCOL.read_bytes())
    check(rules["id"] == "contingency-frontier-1" and rules["pass_95"] is None and
          rules["input"]["digest"] == publication.BUNDLE, "Unexpected registration")
    first = bundle["trial"]["actions"][0]["result"]
    check(first["scenario_id"] == "normal" and first["arm"] == "published", "Need published reference")
    check(bundle["study"]["limits"] == {"seconds":20, "memory_mib":768, "workers":1},
          "Resource limits changed")
    return bundle["doc"], first["plan"], bundle["recipes"]


def arms(recipes):
    yield from (Arm(name) for name in recipes)
    for name, recipe in recipes.items():
        if recipe["new_students"]:
            yield Arm(name, "lecture", 10)
            yield Arm(name, "laboratory", 10)
            yield from (Arm(name, "pair", q) for q in range(1, 11))


def extra(doc, event, arm):
    """A separate offer, enumerated before registration. It may still remain closed.

    The added link is restricted to the new roster by an explicit treatment check.
    No student attribute, request, eligibility record, room, worker or load limit is changed.
    """
    if arm.treatment == "original":
        check(arm.capacity == 0, "Unexpected base capacity")
        return
    selected = {"lecture": ("LEC",), "laboratory": ("LAB",), "pair": ("LEC", "LAB")}
    check(arm.treatment in selected and event["new_students"] and
          type(arm.capacity) is int and 1 <= arm.capacity <= 10 and
          (arm.treatment == "pair" or arm.capacity == 10), "Unregistered treatment")
    course = event["target_course"]
    by_kind = {s["component"]:s for s in doc["sections"] if s["course"] == course}
    choices = []
    first = date.fromisoformat(event["cutoff"])
    check(first.weekday() == 0, "Expected Monday")
    for pair in combinations(STARTS, 2):
        spans = []
        for key in pair:
            item, = doc["patterns"][key]
            offset = "MTW".index(item["days"])
            spans.append(dict(date=(first + timedelta(days=offset)).isoformat(),
                              start=item["start"], end=item["end"]))
        label = "catchup-" + "-".join(pair)
        check(label not in doc["patterns"], "Pattern already exists")
        doc["patterns"][label] = spans
        choices.append(label)
    for kind in selected[arm.treatment]:
        row = deepcopy(by_kind[kind])
        room = "hall-spare" if kind == "LEC" else "lab-spare"
        row.update(id=NAMES[kind], link="late-start", options=[
            dict(id=k, pattern=k, room=room, teachers=["reserve"], capacity=arm.capacity)
            for k in choices])
        doc["sections"].append(row)


def prepare(source, arm):
    original, normal, recipes = source
    check(arm in set(arms(recipes)) and type(arm.capacity) is int, "Unexpected scenario")
    recipe = recipes[arm.unit]
    doc = deepcopy(original)
    extra(doc, recipe, arm)
    before = dict(normal, input_hash=digest(doc))
    event = bind(doc, before, recipe)
    state = impact(doc, before, event)
    d = state["changed"]
    check(state["before"]["K"] == state["before"]["N"] == original["population"]["enrolled_count"]
          and state["intact"].isdisjoint(state["affected"]), "Original population mismatch")
    check(len(d["students"]) == len(original["students"]) + len(recipe["new_students"])
          and set(d["history"]["delivered"]) == normal["open"].keys(), "Unresolved history")
    count = len(before["open"])
    limit = SPEC["levels"].get(recipe["level"], {"max_changed_share":1})["max_changed_share"]
    state.update(event=event, original=doc, normal=before, arm=arm, ceiling=count * round(limit*100) // 100)
    return state


def eligibility(state, plan):
    """The additional restriction applies even to a hard-valid campus solution."""
    entrants = state["entrants"]
    added = set(NAMES.values())
    for person, requests in plan["assignments"].items():
        for items in requests.values():
            for request in items:
                for section in request["sections"]:
                    check((section in added) == (person in entrants), "Wrong late-start eligibility")
