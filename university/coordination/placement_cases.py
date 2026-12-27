"""Registered synthetic multi-room systems and unchanged public-simulation inputs."""
from __future__ import annotations

from copy import deepcopy
from itertools import product

from ..campus import fixtures as f
from ..campus.protocol import digest, freeze
from .oracle import require

SIZES = (800, 4000, 10000, 50000)
SHOCKS = (0, 1, 2)


def faculty(name, courses, count):
    return f.staff(name, courses, max_minutes=660 if count == 2 else 900, max_sections=count,
                   max_daily=120, max_weekly=240)


def system(n):
    if n < 400 or n % 400:
        raise ValueError("Use complete 400-person blocks")
    count = n // 400
    d = f.system("dated-enrollment", n)
    d["scenario_id"] = f"shared-{n}"
    d["calendar"].update(last="2026-10-02", breaks=[dict(first="2026-09-07", last="2026-09-07")])
    d["patterns"] = {
        "C": [f.slot("MW", "09:00", "10:00")], "C-alt": [f.slot("MW", "08:00", "09:00")],
        "H": [f.slot("MW", "10:15", "11:15")], "H-alt": [f.slot("MW", "12:00", "13:00")],
        "D0": [f.slot("T", "09:00", "10:00")], "D1": [f.slot("R", "09:00", "10:00")],
        "E": [f.slot("F", "09:00", "10:00")], "E-alt": [f.slot("F", "11:00", "12:00")]
    }
    for key, periods in list(d["patterns"].items()):
        d["patterns"][key + "-copy"] = deepcopy(periods)
    d["travel"] = {"Main": {"North": 12, "Studio": 15},
                   "North": {"Main": 15, "Studio": 10},
                   "Studio": {"Main": 20, "North": 12}}
    d["teachers"] = [faculty("standby", [f"B{b}-{kind}0" for b in range(count)
                                          for kind in ("C", "E")], 2)]
    d["rooms"] = [f.building("swing", 100, "Main")]
    d["seat_pools"], d["published"], assignments = [], {}, {}

    for block in range(count):
        prefix = f"B{block}-"
        for index in range(4):
            r = f.building(prefix + f"Hall{index}", 100, "Main")
            if index == 0:
                r["unavailable"] = [f.slot("F", "11:00", "12:00")]
            d["rooms"].append(r)
            post = faculty(prefix + f"General{index}",
                           [prefix + f"{kind}{i}" for kind in ("C", "E")
                            for i in (index, (index - 1) % 4)], 2)
            d["teachers"].append(post)
        for index in range(8):
            d["rooms"].extend([f.building(prefix + f"Room{index}", 50, "North"),
                               f.building(prefix + f"Studio{index}", 25, "Studio", features=["discussion"])])
            post = faculty(prefix + f"Department{index}",
                           [prefix + f"H{j}" for j in (index, (index - 1) % 8)], 3)
            if index == 0:
                post["unavailable"] = [f.slot("W", "12:00", "13:00")]
            d["teachers"].append(post)

        def section(cid, index, role, seats):
            general = role in ("C", "E")
            is_discussion = role.startswith("D")
            rooms = "Hall" if general else ("Studio" if is_discussion else "Room")
            staff = "General" if general else "Department"
            size = 4 if general else 8
            sid = cid + ("-" + role if is_discussion else "-L")
            clocks = [role] if is_discussion else [role, role + "-alt"]
            options = []
            for clock, dr, dt in product(clocks, (0, 1), (0, 1)):
                name = f"{clock}-{dr}-{dt}"
                rid = prefix + rooms + str((index + dr) % size)
                tid = prefix + staff + str((index + dt) % size)
                # Distinct pattern IDs can encode identical dated recurrence.
                pattern = clock + "-copy" if dt else clock
                options.append(f.option(name, pattern, rid, tid, seats))
            if general and index == 0:
                options.append(f.option("relief", role, "swing", "standby", seats))
            d["sections"].append(f.section(sid, cid, options, "DIS" if is_discussion else "LEC",
                                            intensity=4 if role in ("C", "H") else 3,
                                            features=["discussion"] if is_discussion else [],
                                            reserves={"priority": seats // 5}))
            d["published"][sid] = options[0]["id"]
            return sid

        for i in range(4):
            for kind in ("C", "E"):
                code = prefix + kind + str(i)
                d["courses"].append(f.course(code))
                section(code, i, kind, 100)
        for i in range(8):
            code = prefix + f"H{i}"
            lecture = section(code, i, "H", 50)
            discussions = [section(code, i, f"D{j}", 25) for j in range(2)]
            sets = [dict(id=f"pair-{j}", sections=[lecture, sid], any_tags=[code],
                         source="Synthetic departmental registration rule")
                    for j, sid in enumerate(discussions)]
            d["courses"].append(f.course(code, components=["LEC", "DIS"], registration_sets=sets))
            d["seat_pools"].append(dict(id=code + "-shared", sections=discussions, capacity=50,
                                         source="One synthetic discussion budget"))
            core, elective = prefix + f"C{i // 2}", prefix + f"E{i % 4}"
            for j in range(50):
                uid = prefix + f"U{i}-{j:02}"
                d["students"].append(f.person(
                    uid, [core, code, elective], majors=[prefix + f"Program{i}"],
                    disciplines=["Division-" + str(i % 2)], year=str(1 + j % 4),
                    tags=[code] + (["priority"] if j < 10 else []),
                    atomic_requests=[dict(id="whole", requests=["R1", "R2", "R3"],
                                          source="Synthetic integrated three-course pathway")]))
                assignments[uid] = {
                    "R1": [dict(course=core, sections=[core + "-L"])],
                    "R2": [dict(course=code, sections=[lecture, discussions[j % 2]])],
                    "R3": [dict(course=elective, sections=[elective + "-L"])],
                }
    return d, dict(input_hash=digest(d), open=d["published"].copy(), assignments=assignments)


def incident(d, plan, blocks):
    if blocks not in (1, 2):
        raise ValueError("One or two registered disruptions only")
    return dict(event="compound", level="light", seed=260902, cutoff="2026-09-21",
                teachers=[f"B{i}-General0" for i in range(blocks)],
                rooms=[f"B{i}-Hall0" for i in range(blocks)], sections=[], buildings=[],
                minutes=0, new_students=[], target_course=None,
                input_hash=digest(d), original_hash=digest(plan),
                basis="Fixed multi-room development test with no surge or travel shock")


def public_names():
    from ..madison.registration import cases
    from ..viterbi.room_grid import panels
    uw = ["fig-" + case["id"] for case in cases()]
    usc = [case["scenario_id"] for case in panels() if case["increment"] == 0]
    require(len(uw) == 9 and len(usc) == 30, "Public fixture roster changed")
    return uw + usc


def public():
    from ..madison import reassign
    from ..viterbi import room_grid, room_run
    for case, base, first, old, protected in reassign.original():
        d, _, plan = reassign.prepare(base, first, old, "shared-book")
        yield "fig-" + case["id"], d, plan
    for panel in room_grid.panels():
        if panel["increment"] != 0:
            continue
        d = room_run.build(panel)
        prior = room_run.reference(panel, d, freeze(d))
        yield panel["scenario_id"], d, prior[2] if prior else None
