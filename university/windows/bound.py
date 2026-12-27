"""Independent optimistic upper bounds for the finite rights in the windows study."""
from __future__ import annotations

from collections import Counter, defaultdict
from itertools import combinations

from ..campus.schema import check


def claims(state):
    doc, plan, event = state["original"], state["normal"], state["event"]
    room_place = {r["id"]:r["building"] for r in doc["rooms"]}
    shut = set(event["rooms"]) | {key for key, b in room_place.items() if b in event["buildings"]}
    absent = set(event["teachers"])
    off = set(event["sections"])
    courses = defaultdict(dict)
    for sec in doc["sections"]:
        if sec["id"] in plan["open"]:
            courses[sec["course"]][sec["component"]] = sec
    people = Counter()
    for pid, person in plan["assignments"].items():
        line, = person["R1"]
        code = line["course"]
        check({s["id"] for s in courses[code].values()} == set(line["sections"]), "Broken cohort")
        people[code] += 1
    seen = set()
    for code, pair in sorted(courses.items()):
        h, l = [pair[k]["id"] for k in ("LEC","LAB")]
        teacher = set()
        defaults = {}
        for kind,s in pair.items():
            sid = s["id"]
            a, = (opt for opt in s["options"] if opt["id"] == plan["open"][sid])
            defaults[kind] = a["pattern"]
            check(a["capacity"] == people[code] == 10 and a["room"] == sid
                  and len(a["teachers"]) == 1, "Unexpected class")
            t, = a["teachers"]
            teacher.add(t)
            for o in s["options"]:
                place = {"LEC":"hall-spare", "LAB":"lab-spare"}[kind]
                check(o["teachers"] in ([t],["reserve"]) and o["room"] in (sid,place)
                      and o["capacity"] == people[code], "Unexpected instructor or room")
        current, = teacher
        check(current != "reserve" and current not in seen, "Shared incumbent instructor")
        seen.add(current)
        check(defaults["LEC"] == "M1" and defaults["LAB"] in ("late","T1")
              and doc["travel"][room_place[h]][room_place[l]] == 10, "Different transfer")
        invalid = sum(section in off or section in shut or current in absent for section in (h,l))
        transfer = defaults["LAB"] == "late" and 10 + event["minutes"] > 15
        floor = max(invalid, int(transfer))
        yield dict(size=people[code], necessary=floor, absent=current in absent,
                   canceled=h in off or l in off, hall=h in shut, lab=l in shut)


def bound(state):
    rows = list(claims(state))
    check(sum(r["size"] for r in rows if r["necessary"]) == len(state["affected"]),
          "Injury differs from independent calculation")
    doc = state["original"]
    event = state["event"]
    cap = state["ceiling"]
    reserve, = (t for t in doc["teachers"] if t["id"] == "reserve")
    check(reserve["max_sections"] == 3 and reserve["max_minutes"] == 240, "Different reserve")
    possible = []
    for key in ("hall-spare","lab-spare"):
        room, = (r for r in doc["rooms"] if r["id"] == key)
        clocks = {o["pattern"] for s in doc["sections"] if s["id"] in state["normal"]["open"]
                  for o in s["options"] if o["room"] == key}
        check(clocks <= {"M1","M2","M3","T1","W1"} and all(
              len(doc["patterns"][p]) == 1 for p in clocks), "Unregistered room shifts")
        possible.append(0 if key in event["rooms"] or room["building"] in event["buildings"] else len(clocks))
    reserve_free = 0 if "reserve" in event["teachers"] else 3
    floor = sum(x["necessary"] for x in rows)
    candidates = [r for r in rows if not r["canceled"]]
    entrants = len(state["entrants"]) if state["policy"].late_pair else 0
    profiles = []
    for k in range(len(candidates)+1):
        for block in combinations(candidates,k):
            staff = 2*sum(x["absent"] for x in block)
            need = [sum(x[key] for x in block) for key in ("hall","lab")]
            if any(a > b for a,b in zip(need,possible,strict=True)):
                continue
            intact = sum(x["size"] for x in block if x["necessary"] == 0)
            injured = sum(x["size"] for x in block if x["necessary"] > 0)
            for add in ([0,entrants] if entrants else [0]):
                extra = 2 if add else 0
                # If the reserve teaches both new sections, it lacks two
                # remaining duty slots to cover a whole absent instructor.
                if staff + extra > reserve_free:
                    continue
                profiles.append((intact,injured,intact+injured+add,-(floor+extra)))

    def best(limit):
        choices = [q for q in profiles if limit is None or -q[3] <= limit]
        if not choices:
            return None
        return dict(upper=max(q[2] for q in choices), best=list(max(choices)))
    return dict(floor=floor, cap=cap, replacement_slots=possible, reserve=reserve_free,
                absent=sum(x["absent"] for x in rows), canceled=sum(x["canceled"] for x in rows),
                unrestricted=best(None), capped=best(cap))
