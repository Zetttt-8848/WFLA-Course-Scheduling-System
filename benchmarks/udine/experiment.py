"""Fixed 6 × 12 × 2 design. See protocol.md. No network requests here."""

import hashlib
import platform

from .checker import Lecture, berlin_plan, evaluate, parse
from .sources import BASE, PINS, load

BUDGET = 5
SUCCESS = ("OPTIMAL", "FEASIBLE")
KINDS = ("room", "teacher")
METHODS = ("direct", "full")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def load_inputs(cache):
    accepted = {}
    inputs = {}
    for key, manifest in PINS.items():
        texts = load(cache, key)
        instance = parse(texts["ctt"])
        require(
            instance == parse(texts["ectt"], extended=True),
            f"{key} disagrees with the Udine UD2 projection",
        )
        rows = berlin_plan(texts["sol"])
        base = evaluate(instance, rows)
        require(
            not base["issues"] and base["score"] == manifest["score"],
            f"{key} does not reproduce the public score",
        )
        eligible = base["capacity_shortfall_events"] == 0
        require(eligible == (key != "comp01"), f"{key} unexpected capacity result")
        inputs[key] = {**base, "lectures": len(rows), "eligible": eligible}
        if eligible:
            accepted[key] = (instance, rows)
    return inputs, accepted


def samples(n):
    require(n >= 12, "At least 12 lectures required")
    return [((2 * i + 1) * n) // 24 for i in range(12)]


def problem(instance, rows, index, kind):
    """Course bans apply to a course, not necessarily all courses of its teacher."""
    require(kind in KINDS, "Unknown outage")
    target = rows[index]
    periods = instance.periods
    events = []
    for j, (d, p, key, r) in enumerate(rows):
        c = instance.courses[key]
        require(c.size <= instance.rooms[r], "Capacity-incompatible baseline")
        resources = ["course:" + key, "teacher:" + c.teacher]
        resources.extend(
            "curriculum:" + g for g, items in instance.curricula.items() if key in items
        )
        events.append(
            dict(
                id=str(j),
                start=d * periods + p,
                duration=1,
                room=r,
                size=c.size,
                resources=resources,
                starts=[
                    d * periods + t for t in range(periods) if (key, d, t) not in instance.banned
                ],
                rooms=[s for s, cap in instance.rooms.items() if cap >= c.size],
                locked=d != target.day,
            )
        )
    rid = target.room if kind == "room" else instance.courses[target.course].teacher
    blocked = [
        {"resource": "course:" + k, "slot": d * periods + p} for k, d, p in sorted(instance.banned)
    ]
    return dict(
        days=instance.days,
        periods=periods,
        breaks=[],
        rooms=dict(instance.rooms),
        events=events,
        blocked=blocked,
        outages=[{"resource": kind + ":" + rid, "slot": target.day * periods + target.period}],
    )


def single_options(instance, rows, index, kind):
    """Enumerate every legal direct-only move independent of the repair model."""
    d, p, k, r = rows[index]
    c = instance.courses[k]
    conflicts = {a for a, v in instance.courses.items() if v.teacher == c.teacher}
    for members in instance.curricula.values():
        if k in members:
            conflicts.update(members)
    used = set()
    unavailable = {p} if kind == "teacher" else set()
    for j, (day, t, key, room) in enumerate(rows):
        if j == index or day != d:
            continue
        used.add((t, room))
        if key in conflicts:
            unavailable.add(t)
    if kind == "room":
        used.add((p, r))
    return {
        (t, room)
        for t in range(instance.periods)
        if t not in unavailable and (k, d, t) not in instance.banned
        for room, cap in instance.rooms.items()
        if cap >= c.size and (t, room) not in used
    }


def replay_changes(instance, rows, index, kind, changes, direct):
    """Reconstruct a week from original lecture indices and independently check it."""
    result = list(rows)
    touched = set()
    moves = []
    for item in changes:
        j = int(item["id"])
        require(0 <= j < len(rows) and j not in touched, "Unexpected or repeated change")
        touched.add(j)
        d, p, k, r = rows[j]
        a, b = divmod(item["start"], instance.periods)
        require(d == a == rows[index].day and (not direct or j == index), "Scope violation")
        require(
            (item["old_start"], item["old_room"]) == (d * instance.periods + p, r), "Wrong origin"
        )
        require((p, r) != (b, item["room"]), "Unchanged event reported")
        result[j] = Lecture(a, b, k, item["room"])
        moves.append(
            {
                "index": j,
                "shift": b - p,
                "room_changed": r != item["room"],
                "room_index": sorted(instance.rooms).index(item["room"]),
            }
        )
    require(index in touched, "Target event missing from changes")
    target = rows[index]
    for d, p, k, r in result:
        if (d, p) == (target.day, target.period):
            blocked = (
                r == target.room
                if kind == "room"
                else instance.courses[k].teacher == instance.courses[target.course].teacher
            )
            require(not blocked, "Closed resource still in use")
    after = evaluate(instance, result)
    require(
        not after["issues"] and not after["capacity_shortfall_events"],
        f"UD2/capacity recheck failed: {after}",
    )
    return after, sorted(moves, key=lambda m: m["index"])


def run_method(instance, rows, index, kind, base, options, direct):
    from repair import solve

    case = problem(instance, rows, index, kind)
    report = solve(case, direct=direct, seconds=BUDGET)
    return check_method(instance, rows, index, kind, base, options, direct, case, report)


def check_method(instance, rows, index, kind, base, options, direct, case, report):
    from repair import verify

    status = report["status"]
    require(status in (*SUCCESS, "UNKNOWN", "INFEASIBLE"), f"Unexpected engine status: {status}")
    if status not in SUCCESS:
        require(not report.get("changes"), "Unverified moves returned")
        if status == "INFEASIBLE":
            require(not options, "Direct enumeration contradicts infeasibility")
        return {"status": status, "metrics": None, "delta": None}
    issues = verify(case, report, direct=direct)
    require(not issues, f"Engine verifier failed: {issues}")
    after, moves = replay_changes(instance, rows, index, kind, report["changes"], direct)
    metrics = report["metrics"]
    require(
        metrics["changed"] == len(moves)
        and metrics["retimed"] == sum(m["shift"] != 0 for m in moves),
        "Change counts do not match the witness",
    )
    if direct:
        action = report["changes"][0]
        require(
            (action["start"] % instance.periods, action["room"]) in options,
            "Not a legal direct move",
        )
        if status == "OPTIMAL":
            nearest = min(abs(p - rows[index].period) for p, _ in options)
            require(
                nearest == metrics["distance"], "Direct solution is not at minimum displacement"
            )
    elif options and status == "OPTIMAL":
        possible = min(
            (
                int(p != rows[index].period),
                1,
                instance.courses[rows[index].course].size,
                abs(p - rows[index].period),
            )
            for p, _ in options
        )
        actual = tuple(metrics[k] for k in ("retimed", "changed", "student_periods", "distance"))
        require(actual <= possible, "Claimed optimum loses to a direct assignment")
    return {
        "status": status,
        "metrics": metrics,
        "score": after["score"],
        "delta": after["score"] - base["score"],
        "term_deltas": {k: v - base["terms"][k] for k, v in after["terms"].items()},
        "moves": moves,
    }


def cases(accepted):
    for key, (instance, rows) in accepted.items():
        for sample, index in enumerate(samples(len(rows)), 1):
            for kind in KINDS:
                case = f"{key}-{sample:02}-{kind}"
                options = single_options(instance, rows, index, kind)
                record = {
                    "case": case,
                    "instance": key,
                    "outage": kind,
                    "index": index,
                    "target_size": instance.courses[rows[index].course].size,
                    "direct_options": len(options),
                }
                yield record, instance, rows, options


def protocol_hash():
    return hashlib.sha256((BASE / "protocol.md").read_text(encoding="utf-8").encode()).hexdigest()


def run(cache, progress=None):
    import ortools

    inputs, accepted = load_inputs(cache)
    records = []
    for record, instance, rows, options in cases(accepted):
        for method in METHODS:
            record[method] = run_method(
                instance,
                rows,
                record["index"],
                record["outage"],
                inputs[record["instance"]],
                options,
                method == "direct",
            )
        records.append(record)
        if progress:
            progress(record)
    require(len(records) == 144, "Missing cases")
    return {
        "protocol": "udine-v1",
        "protocol_sha256": protocol_hash(),
        "python": platform.python_version(),
        "ortools": ortools.__version__,
        "seconds_per_method": BUDGET,
        "inputs": inputs,
        "records": records,
    }
