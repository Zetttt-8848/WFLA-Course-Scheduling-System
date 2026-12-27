"""Deterministic development systems. All names, requests and resources are fictional."""
from __future__ import annotations

from ..campus import fixtures as f
from ..campus.protocol import digest


def unequal(sizes=(8, 11, 17, 24), seats=52, blocked=4):
    n = sum(sizes) + blocked
    d = f.capacity_demo(seats, n)
    d["school_id"] = "comparison.example"
    d["scenario_id"] = f"groups-{n}-{seats}-{blocked}"
    offset = 0
    for index, size in enumerate(sizes):
        for p in d["students"][offset:offset + size]:
            p["majors"] = [f"Major{index}"]
        offset += size
    for p in d["students"][offset:]:
        p.update(majors=["Blocked"], year="2", unavailable=[f.slot("M", "09:00", "10:00")])
    return d


def stress(n):
    d = f.capacity_demo((94 * n + 99) // 100, n)
    d["school_id"] = "demographics.example"
    for i, p in enumerate(d["students"]):
        p.update(majors=[f"M{i // 10}"], year=str(1 + i % 4),
                 disciplines=[f"D{(i // 10) % 12}"])
        if not i % 100:
            p["unavailable"] = [f.slot("M", "09:00", "10:00")]
    return d


def recovery_system():
    d = f.system("contingency", 100)
    d["patterns"]["late"] = [f.slot("M", "10:15", "11:15")]
    d["rooms"] = [f.building("hall-spare", 10, "West"),
                  f.building("lab-spare", 10, "West", features=["lab"])]
    d["teachers"] = [f.staff("reserve", [f"A{i}" for i in range(10)],
                             max_sections=3, max_daily=120, max_minutes=240)]
    published, assignments = {}, {}
    for i in range(10):
        c, teacher, hall, lab = f"A{i}", f"T{i}", f"H{i}", f"L{i}"
        d["rooms"].extend([f.building(hall, 10, f"North-{i}"),
                           f.building(lab, 10, f"South-{i}", features=["lab"])])
        d["teachers"].append(f.staff(teacher, [c], max_sections=2, max_daily=120, max_minutes=240))
        d["courses"].append(f.course(c, components=["LEC", "LAB"],
                                      contact_minutes={"LEC": 120, "LAB": 120}))
        for section, kind, when, room, spare in [
            (hall, "LEC", "M1", hall, "hall-spare"),
            (lab, "LAB", "late", lab, "lab-spare")
        ]:
            options = [f.option("original", when, room, teacher, 10),
                       f.option("substitute", when, room, "reserve", 10)]
            for shift in ("T1", "W1"):
                options += [f.option(f"move-{shift}", shift, spare, teacher, 10),
                            f.option(f"both-{shift}", shift, spare, "reserve", 10)]
            d["sections"].append(f.section(section, c, options, component=kind,
                                            intensity=4, features=["lab"] if kind == "LAB" else [],
                                            link=f"cohort-{i}"))
            published[section] = "original"
        for j in range(10):
            uid = f"U{i}-{j}"
            d["students"].append(f.person(uid, [c], year=str(1 + j % 4), majors=[f"M{i}"]))
            assignments[uid] = {"R1": [dict(course=c, sections=[hall, lab])]}
    buildings = sorted({r["building"] for r in d["rooms"]})
    d["travel"] = {a: {b: 10 for b in buildings if a != b} for a in buildings}
    d["published"] = published
    return d, dict(input_hash=digest(d), open=published.copy(), assignments=assignments)


def tiny():
    """Three people, two linked components and optional competing placements."""
    d = f.system("enumerated", 3)
    d["courses"] = [f.course("A", components=["LEC", "LAB"])]
    d["rooms"] = [f.building("X", 3, features=["lab"]), f.building("Y", 3, features=["lab"])]
    d["teachers"] = [f.staff("T", ["A"]), f.staff("U", ["A"])]
    d["sections"] = [
        f.section("H", "A", [f.option("x", "M1", "X", "T", 3),
                             f.option("y", "M2", "Y", "U", 2)], link="p"),
        f.section("L", "A", [f.option("a", "M1", "X", "U", 3),
                             f.option("b", "M2", "Y", "T", 3),
                             f.option("c", "T1", "Y", "U", 2)],
                  component="LAB", link="p", features=["lab"])
    ]
    d["students"] = [f.person(f"P{i}", ["A"], majors=[f"M{i % 2}"]) for i in range(3)]
    d["published"] = {"H": "x", "L": "b"}
    return d, dict(input_hash=digest(d), open=d["published"].copy(),
                   assignments={p["id"]: {"R1": [dict(course="A", sections=["H", "L"])]}
                                for p in d["students"]})


DEVELOPMENT = {
    "capacity": f.capacity_demo, "joint": f.joint_demo, "linked": f.cross_listed,
    "registration": f.registration_demo,
    "transfer": lambda: f.registration_budget(0, redistribute=True),
    "concentration": f.concentration, "unequal": unequal,
    "contingency": lambda: recovery_system()[0],
}
STRESS = (1000, 10000, 50000)
