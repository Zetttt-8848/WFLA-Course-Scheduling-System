"""Reproducible small-instance cross-check of the repair engine.

Run from the repository root:

    python -m benchmarks.oracle --seed 8848 --cases 600

Use --out PATH for a new summary file. A mismatch aborts the run and names
the one-based case number. Re-run with the same seed and that many cases.

The reference search uses no solver, model helpers, interval pooling or
weighted objective. It enumerates legal (start, room) pairs, excludes collisions
by occupied (resource, slot) pairs, and compares integer tuples directly.
All components are nonnegative, so a partial cost no better than the best
complete cost can be pruned. Tied room choices do not need to match.

Every twentieth input is a structured staffing disruption. Private, mutually
independent rooms and resources enlarge these cases to exercise the engine's
time relaxation. The DFS still considers their alternatives, in input order
after the interacting core. Keeping them unchanged has zero cost, so once a
witness is found all costlier completions of that core are pruned.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
from random import Random

import ortools

from repair import solve, verify


METRICS = ("retimed", "changed", "student_periods", "distance")
ZERO = (0, 0, 0, 0)
PATTERNS = ("time_swap", "room_chain", "double", "infeasible", "rematch", "large_weights")


def _pairs(entries):
    return {(row["resource"], row["slot"]) for row in entries}


def _resources(event, start, room):
    tags = event["resources"] + (["room:" + room] if room else [])
    return {(tag, t) for tag in tags for t in range(start, start + event["duration"])}


def _fits(start, duration, periods, breaks):
    day, offset = divmod(start, periods)
    last_day, last_offset = divmod(start + duration - 1, periods)
    return day == last_day and all(b <= offset or b > last_offset for b in breaks)


def _options(problem, direct):
    outages = _pairs(problem["outages"])
    banned = outages | _pairs(problem["blocked"])
    choices = {}
    for event in problem["events"]:
        old, old_room = event["start"], event["room"]
        hit = bool(_resources(event, old, old_room) & outages)
        immutable = event["locked"] or (direct and not hit)
        records = []
        for t in event["starts"]:
            if not _fits(t, event["duration"], problem["periods"], problem["breaks"]):
                continue
            for room in event["rooms"] or [""]:
                changed = (t, room) != (old, old_room)
                if (immutable and changed) or (room and problem["rooms"][room] < event["size"]):
                    continue
                used = _resources(event, t, room)
                if used & banned:
                    continue
                cost = (int(t != old), int(changed), event["duration"] * event["size"] if changed else 0,
                        abs(t - old))
                records.append((cost, used, t, room))
        choices[event["id"]] = sorted(records, key=lambda rec: rec[0])
    return choices


def _add(a, b):
    return tuple(x + y for x, y in zip(a, b))


def exhaustive(problem, *, direct=False):
    """Return the exact minimum tuple, or None if there is no legal assignment."""
    domains = list(_options(problem, direct).values())
    best = None

    def visit(i, cost, occupied):
        nonlocal best
        if best is not None and cost >= best:
            return
        if i == len(domains):
            best = cost
            return
        for delta, slots, _, _ in domains[i]:
            if occupied.isdisjoint(slots):
                visit(i + 1, _add(cost, delta), occupied | slots)

    visit(0, ZERO, set())
    return best


def _replay(problem, changes, direct):
    """Check the reported witness against the DFS domains, including unchanged events."""
    domains = _options(problem, direct)
    assignments = {c["id"]: (c["start"], c["room"]) for c in changes}
    if len(assignments) != len(changes) or assignments.keys() - domains.keys():
        raise AssertionError("duplicate or unknown event")
    total, occupied = ZERO, set()
    for e in problem["events"]:
        position = assignments.get(e["id"], (e["start"], e["room"]))
        for cost, slots, t, room in domains[e["id"]]:
            if position == (t, room) and occupied.isdisjoint(slots):
                occupied.update(slots)
                total = _add(total, cost)
                break
        else:
            raise AssertionError(f"invalid placement for {e['id']}")
    return total


def _entries(pairs):
    return [{"resource": r, "slot": t} for r, t in pairs]


def _random_problem(rng):
    """Produce a collision-free baseline. Candidate starts can include invalid boundaries."""
    while True:
        days, periods = rng.randint(1, 2), rng.randint(2, 4)
        slots = days * periods
        rooms = {r: rng.randint(2, 5) for r in "ABC"[:rng.randint(2, 3)]}
        breaks = [rng.randint(1, periods - 1)] if rng.random() < 0.3 else []
        scheduled, busy = [], set()
        for idx in range(rng.randint(2, 6)):
            for _ in range(15):
                duration = rng.choice([1, 1, 1, 2, 2, min(periods, 3)])
                t = rng.randrange(slots)
                if not _fits(t, duration, periods, breaks):
                    continue
                resources = rng.sample(["teacher:1", "teacher:2", "group:1", "group:2"], rng.randint(0, 2))
                locked = rng.random() < 0.12
                r = "" if locked and rng.random() < 0.2 else rng.choice(list(rooms))
                event = dict(id=f"E{idx}", duration=duration, size=rng.randint(0, rooms.get(r, 5)),
                             resources=resources, start=t, room=r, locked=locked)
                used = _resources(event, t, r)
                if busy & used:
                    continue
                busy.update(used)
                event["starts"] = sorted({t} | {p for p in range(slots) if rng.random() < 0.47})
                event["rooms"] = sorted({r} | {k for k in rooms if rng.random() < 0.7}) if r else []
                scheduled.append(event)
                break
        if len(scheduled) >= 2:
            break
    known = sorted({"room:" + r for r in rooms} | {k for e in scheduled for k in e["resources"]})
    blocked = [(r, t) for r in known for t in range(slots) if (r, t) not in busy and rng.random() < 0.12]
    outages = [rng.choice(sorted(busy)) if busy and rng.random() < 0.82
               else (rng.choice(known), rng.randrange(slots)) for _ in range(rng.randint(1, 3))]
    return dict(days=days, periods=periods, breaks=breaks, rooms=rooms, events=scheduled,
                blocked=_entries(blocked), outages=_entries(outages))


def padded_problem(pattern):
    """Support same-day relaxation tests without an exponentially large interacting core."""
    if pattern not in PATTERNS:
        raise ValueError("unknown pattern")
    large = pattern == "large_weights"
    rooms = {"A": 24, "B": 24, "C": 24}
    events = []

    def event(name, t, alternatives, room, allowed, staff, size=8, duration=1, locked=False):
        events.append(dict(id=name, start=t, starts=alternatives, duration=duration,
                           room=room, rooms=allowed, size=size, resources=staff, locked=locked))

    outages = [("teacher:1", 0)]
    if pattern in ("time_swap", "infeasible", "large_weights"):
        event("X", 0, [0, 1], "A", ["A"], ["teacher:1", "group:1"])
        event("Y", 1, [1] if pattern == "infeasible" else [0, 1], "B", ["B"], ["group:1"], 14)
    elif pattern == "rematch":
        # After retiming both, X must take C so Y can take A. First-fit tries A for X.
        event("X", 0, [0, 1], "A", ["A", "C"], ["teacher:1"])
        event("Y", 0, [0, 1], "B", ["B", "A"], ["teacher:2"])
        event("Z", 1, [1], "B", ["B"], [], locked=True)
        outages.append(("teacher:2", 0))
    else:
        span = 2 if pattern == "double" else 1
        outages = [("group:1", span - 1)]
        event("X", 0, [0, span], "A", ["A"], ["group:1"], duration=span)
        # Y must move rooms, even though leaving Y in place is feasible without rooms.
        end = 2 * span - 1
        event("Y", end, [end], "A", ["A", "B"], ["teacher:2"], 14)
    capacity, duration = (1_000_000, 32) if large else (5, 1)
    for i in range(36):
        room = f"independent-{i}"
        rooms[room] = capacity
        event(f"P{i}", 0, [0, 64 if large else 2], room, [room], [f"staff:{i}"],
              size=capacity, duration=duration, locked=i >= 32)
    return dict(days=1, periods=96 if large else 4, breaks=[], rooms=rooms,
                events=events, blocked=[], outages=_entries(outages))


def compare(problem, *, direct):
    """Check exact feasibility, objective, and witness. Do not accept a timeout as a proof."""
    expected = exhaustive(problem, direct=direct)
    report = solve(problem, direct=direct, seconds=5)
    if expected is None:
        if report["status"] != "INFEASIBLE" or report["changes"]:
            raise AssertionError(f"expected infeasible, received {report!r}")
    else:
        if report["status"] != "OPTIMAL":
            raise AssertionError(f"expected optimum {expected}, received {report!r}")
        metrics = tuple(report["metrics"][k] for k in METRICS)
        actual = _replay(problem, report["changes"], direct)
        errors = verify(problem, report, direct=direct)
        if errors or metrics != expected or actual != expected:
            raise AssertionError(f"expected {expected}, reported {metrics}, replayed {actual}, errors {errors}")
    return report["status"]


def run(cases=600, seed=8848):
    if cases < 1:
        raise ValueError("cases must be positive")
    rng = Random(seed)
    totals = {"direct": Counter(), "linked": Counter()}
    padded = Counter()
    for i in range(1, cases + 1):
        if i % 20 == 0:
            pattern = PATTERNS[(i // 20 - 1) % len(PATTERNS)]
            padded[pattern] += 1
            problem = padded_problem(pattern)
        else:
            problem = _random_problem(rng)
        for mode in totals:
            try:
                status = compare(problem, direct=mode == "direct")
            except Exception as exc:
                raise AssertionError(f"seed={seed} case={i} mode={mode} error={exc}") from exc
            totals[mode][status] += 1
    return dict(seed=seed, cases=cases, comparisons=2 * cases, mismatches=0,
                random_cases=cases - sum(padded.values()), padded_cases=dict(padded),
                ortools=ortools.__version__, metrics=list(METRICS),
                results={name: dict(counts) for name, counts in totals.items()})


def main():
    parser = argparse.ArgumentParser(description="Cross-check repair solutions with exhaustive DFS.")
    parser.add_argument("--seed", type=int, default=8848)
    parser.add_argument("--cases", type=int, default=600)
    parser.add_argument("--out", type=Path, help="Optional new JSON summary path")
    args = parser.parse_args()
    if args.cases < 1:
        parser.error("cases must be positive")
    text = json.dumps(run(args.cases, args.seed), sort_keys=True, indent=2)
    if args.out:
        with args.out.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
