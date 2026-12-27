"""Check universal full-service bounds directly against requests and physical offers."""
from __future__ import annotations

from collections import Counter
from itertools import product

from ..campus import fixtures as f
from ..campus.audit import audit
from ..campus.protocol import digest
from .oracle import require
from .placement_oracle import example

TINY = ("safe", "room", "teacher", "both", "short", "linked")


def independent_bounds(doc, plan, review):
    """Use raw section capacities and raw request menus, never search variables."""
    require(review["valid"] and review["K"] == review["N"] == len(doc["students"]) and
            review["hard_violations"] == 0 and review["required_met"] == review["required"] and
            review["choice_total"] == review["first_choices"], "Not full primary service")
    require(not ("seat_expansion" in doc or "history" in doc), "Different resource domain")
    courses = {c["id"]: c for c in doc["courses"]}
    aliases = {name: key for key, c in courses.items() for name in [key, *c.get("aliases", ())]}
    sections = {s["id"]: s for s in doc["sections"]}
    required = Counter()
    for student in doc["students"]:
        require(student.get("requests") and not student.get("incomplete"), "Missing demand")
        for request in student["requests"]:
            choices = request["courses"]
            require(len(choices) == request.get("count", 1) == 1 and request.get("mandatory", True) and
                    request.get("primary", choices) == choices, "More than one permissible demand pattern")
            cid = aliases[choices[0]]
            course = courses[cid]
            components = Counter(course["components"])
            require(components and not course.get("additional_components"), "Different component menus")
            for group in course.get("registration_sets", ()):
                actual = Counter(sections[s]["component"] for s in group["sections"])
                require(components == actual and all(sections[s]["course"] == cid for s in group["sections"]),
                        "Registration set does not have fixed component demand")
            for kind, amount in components.items():
                required[cid, kind] += amount
    largest, supplied, occupied = Counter(), Counter(), Counter()
    for sid, s in sections.items():
        key = (s["course"], s["component"])
        external = s.get("occupied", 0)
        for o in s["options"]:
            available = o["capacity"] - external
            largest[key] = max(largest[key], available)
            if plan["open"].get(sid) == o["id"]:
                supplied[key] += available
                occupied[key] += review["occupancy"][sid]["assigned"]
    require(required == occupied == supplied and all(largest[x] > 0 for x in required),
            "Seat demand and the physical certificate differ")
    cells = []
    for (course, kind), demand in sorted(required.items()):
        best = largest[course, kind]
        cells.append([course, kind, demand, best, -(-demand // best)])
    opened = sum(cell[-1] for cell in cells)
    require(opened == len(plan["open"]) == review["open_count"] and
            all(g["K"] == g["N"] for g in review["groups"]), "Did not reach all global bounds")
    return dict(opened=opened, offered=sum(required.values()), components=len(cells),
                component_hash=digest(cells), first_choices=review["first_choices"],
                full=review["K"], teachers=review["teachers_used"], group_count=len(review["groups"]))


def miniature(name):
    if name == "linked":
        d = example()
        d["published"] = {"LEC": "b", "DIS": "e"}
        return d
    require(name in TINY, "Unknown miniature")
    d = f.system("template-" + name, 3)
    broken = name in ("room", "teacher", "both")
    choices = [f.option("safe", "M1", "H1", "T1", 1)]
    if broken:
        choices.append(f.option("clash", "M1", "H0" if name in ("room", "both") else "H1",
                                "T0" if name in ("teacher", "both") else "T1", 1))
    x = f.option("only", "M1", "H0", "T0", 1 if name == "short" else 2)
    d.update(courses=[f.course("X"), f.course("Y")],
             teachers=[f.staff("T0", ["X", "Y"]), f.staff("T1", ["X", "Y"])],
             rooms=[f.building("H0", 2), f.building("H1", 2)],
             sections=[f.section("S-X", "X", [x], required=True),
                       f.section("S-Y", "Y", choices, required=True)],
             students=[f.person("P0", ["X"]), f.person("P1", ["X"]), f.person("P2", ["Y"])],
             published={"S-X": "only", "S-Y": "clash" if broken else "safe"})
    return d


def exhaustive(d):
    """Every permitted placement tuple and all eight enrollment subsets."""
    menus = [[None, *(o["id"] for o in s["options"])] for s in d["sections"]]
    by_course = {course["id"]: [s["id"] for s in d["sections"] if s["course"] == course["id"]]
                 for course in d["courses"]}
    template = d["published"]
    trials = valid = fixed_valid = 0
    best = fixed = None
    frozen = digest(d)
    for placement, served in product(product(*menus), product((0, 1), repeat=len(d["students"]))):
        trials += 1
        opened = {s["id"]: value for s, value in zip(d["sections"], placement, strict=True) if value}
        allocations = {}
        for student, enrolled in zip(d["students"], served, strict=True):
            r = student["requests"][0]
            course = r["courses"][0]
            item = {r["id"]: [dict(course=course, sections=by_course[course])]}
            allocations[student["id"]] = item if enrolled else {}
        reviewed = audit(d, dict(input_hash=frozen, open=opened, assignments=allocations))
        if not reviewed["valid"]:
            continue
        valid += 1
        k = reviewed["K"]
        best = max(best if best is not None else 0, k)
        if opened == template:
            fixed_valid += 1
            fixed = max(fixed if fixed is not None else 0, k)
    return dict(trials=trials, valid=valid, restricted_valid=fixed_valid,
                restricted_K=fixed, unrestricted_K=best)


def microchecks():
    from .fresh import execute
    rows = []
    for name in TINY:
        d = miniature(name)
        direct = exhaustive(d)
        outcome = execute(d)
        raw = outcome["solver"]
        verified = outcome["audit"]
        require(verified["valid"] and raw["complete_search"] and verified["K"] == direct["unrestricted_K"],
                "Fresh solution disagrees with exhaustive search")
        changed_rooms, changed_staff = [], []
        for s in d["sections"]:
            sid = s["id"]
            options = {o["id"]: o for o in s["options"]}
            old = options[d["published"][sid]]
            new = options[raw["plan"]["open"][sid]]
            if new["room"] != old["room"]:
                changed_rooms.append(sid)
            if new["teachers"] != old["teachers"]:
                changed_staff.append(sid)
        require(bool(changed_rooms) == (name in ("room", "both")) and
                bool(changed_staff) == (name in ("teacher", "both")), "Wrong physical transfer")
        if name in ("room", "teacher", "both"):
            require(direct["restricted_valid"] == 0 and verified["K"] == 3 and raw["route"] == "joint",
                    "Failed to recover from an impossible template")
        elif name == "short":
            require(direct["restricted_K"] == verified["K"] == 2 and raw["route"] == "joint",
                    "Invented capacity")
        else:
            require(verified["K"] == direct["restricted_K"] == 3 and raw["route"] == "template",
                    "Did not certify a valid template")
        rows.append(dict(name=name, **direct, K=verified["K"], route=raw["route"],
                         template_status=raw["template"]["status"], changed_rooms=changed_rooms,
                         changed_staff=changed_staff, hard_violations=verified["hard_violations"], pass_95=None))
    return rows
