"""Exhaustive comparisons, structural counterexamples and independent graph checks."""
from collections import defaultdict

from ..campus import fixtures as f
from ..campus.choices import Instance
from ..campus.protocol import digest, freeze
from . import connected_offerings as method, fresh_audit, new_offerings_audit as earlier
from .oracle import require

STRUCTURES = ("room", "teacher", "restore", "mandatory", "minimum", "features", "date", "pool")


def hub(kind, n=16):
    require(kind in STRUCTURES and n >= 16, "Invalid high-degree example")
    doc = f.system("connected-" + kind, n)
    team = kind in ("teacher", "minimum")
    courses = [f"C{i:02}" for i in range(n)]
    if team:
        doc["teachers"].append(f.staff("shared", courses, min_sections=int(kind == "minimum")))
    else:
        doc["rooms"].append(f.building("shared", 1, features=["level"] if kind == "features" else []))
    for i, cid in enumerate(courses):
        sid, uid, tid, rid = (template + str(i) for template in ("S", "P", "T", "R"))
        doc["courses"].append(f.course(cid))
        doc["teachers"].append(f.staff(tid, [cid]))
        doc["rooms"].append(f.building(rid, 1, features=["level"] if kind == "features" and i else []))
        local = f.option("local", "M1", "R0" if i == 1 and kind == "restore" else rid, tid, 1)
        connected = f.option("other", "M2" if kind == "date" and not i else "M1",
                             rid if team else "shared", "shared" if team else tid, 1)
        section = f.section(sid, cid, [local, connected], required=True)
        if kind == "mandatory" and not i:
            section["locked"] = "other"
        doc["sections"].append(section)
        doc["students"].append(f.person(uid, [cid], features=["level"] if kind == "features" and not i else []))
    if kind == "pool":
        doc["seat_pools"] = [dict(id="pool", sections=[s["id"] for s in doc["sections"]],
                                  capacity=n, source="Joint registered seat budget")]
    return doc


def verify_graph(doc, raw):
    info = raw["proposal"]["details"].get("components")
    if not info:
        return None
    inst = Instance(doc)
    parts, pairs, dropped, graph = method.analyze(inst)
    require(all(info[key] == value for key, value in graph.items()), "Different component graph")
    identifiers = {s: i for i, part in enumerate(parts) for s in part}
    require(identifiers.keys() == inst.sections.keys() and
            sum(map(len, parts)) == len(inst.sections), "Sections not partitioned")
    seen = defaultdict(set)
    for s, rec in inst.sections.items():
        seen["course", rec["course"]].add(identifiers[s])
        retained = [p for p in inst.by_section[s] if p.key not in dropped]
        require(retained, "A class was suppressed")
        for x in retained:
            if x.room:
                seen["room", x.room].add(identifiers[s])
            for tid in x.teachers:
                seen["staff", tid].add(identifiers[s])
    require(all(len(v) == 1 for v in seen.values()) and
            all(identifiers[a] == identifiers[b] for a, b in pairs) and
            all(len({identifiers[s] for s in g["sections"]}) <= 1 for g in doc.get("seat_pools", ())),
            "Connected resource split")
    for sid, oid in dropped:
        x = inst.placements[sid, oid]
        require(not inst.sections[sid].get("locked") and
                all(not inst.teachers[t].get("min_sections") and not inst.teachers[t].get("min_minutes")
                    for t in x.teachers), "Immutable role suppressed")
        room = inst.rooms.get(x.room, {})
        def same(y):
            other = inst.rooms.get(y.room, {})
            return (x.seats == y.seats and x.contact == y.contact and x.events == y.events and
                    (x.room is None) == (y.room is None) and room.get("campus") == other.get("campus") and
                    room.get("building") == other.get("building") and
                    set(room.get("features", ())) == set(other.get("features", ())))
        require(any(y.key not in dropped and same(y) for y in inst.by_section[sid]), "Missing equivalent")
    stages = [s for s in raw["proposal"]["details"]["stages"] if s["name"] == "component"]
    for stage, group in zip(stages, parts):
        require(stage["sections"] == digest(group) and stage["size"] == len(group) and
                stage["choices"] == sum(x.key not in dropped for s in group for x in inst.by_section[s]),
                "Unregistered block or wrong choice count")
    if raw["route"] == "constructed":
        require(not dropped.intersection(raw["plan"]["open"].items()), "Combined grid used a deferred option")
    return graph


def checks():
    exhaustive, structural = [], []
    for name, original in earlier.examples():
        doc = method.earlier.without_hints(original)
        pair = earlier.compare(original, doc)
        m = freeze(doc, variant="stress")
        expected = earlier.enumerate_all(original)
        raw = method.solve(doc, seed=m["seed"], **m["limits"])
        result, summary, _ = method.review(doc, m, raw)
        require(summary["K"] == expected["K"], "Wrong miniature service")
        original_check = earlier.dual(original, raw["plan"], result)
        graph = verify_graph(doc, raw)
        exhaustive.append(dict(name=name, **expected, verified=bool(original_check), pair=pair,
                               route=raw["route"], proposal=raw["proposal"]["status"],
                               graph=graph, pass_95=None))
    for kind in STRUCTURES:
        d = hub(kind)
        doc = method.earlier.without_hints(d)
        m = freeze(doc, variant="stress")
        raw = method.solve(doc, seed=m["seed"], **m["limits"])
        review, summary, _ = method.review(doc, m, raw)
        require(earlier.dual(d, raw["plan"], review)["verified"] and summary["K"] == 16,
                "Missing complete structural witness")
        bound = fresh_audit.independent_bounds(doc, raw["plan"], review)
        graph = verify_graph(doc, raw)
        require(graph["before"]["count"] == 1 and bound["full"] == 16, "Unexpected original structure")
        if kind == "restore":
            require(raw["route"] == "joint" and raw["proposal"]["restoration"]["deferred_restored"] == 16 and
                    "other" in raw["plan"]["open"].values(), "Did not restore an essential position")
        if kind in ("room", "teacher"):
            require(graph["after"]["count"] == 16 and graph["deferred"] == 16, "Failed to separate rooms or staff")
        if kind == "minimum":
            require(graph["deferred"] == 0 and review["taught"]["shared"], "Dropped a contractual minimum")
        if kind == "mandatory":
            require(raw["plan"]["open"]["S0"] == "other", "Lost a hard lock")
        if kind in ("features", "date", "mandatory"):
            require(graph["deferred"] == 15, "Merged unequal or immutable positions")
        if kind == "pool":
            require(graph["after"]["count"] == 1, "Shared pool was split")
        structural.append(dict(name=kind, graph=graph, K=summary["K"], bound=bound,
                               route=raw["route"], proposal=raw["proposal"]["status"], pass_95=None))
    return dict(exhaustive=exhaustive, structural=structural)
