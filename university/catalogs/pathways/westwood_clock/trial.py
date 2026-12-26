"""Exact enumeration for the observed teaching intervals in one illustrative quarter only."""
from __future__ import annotations

from collections import defaultdict
from itertools import product
from math import prod

from ...verify import require

DAYS = "MTWRF"
BOUNDARIES = [9 * 60, 17 * 60]
COSTS = ["peak_span", "weekly_gap", "edge_minutes"]


def _minute(hm):
    h, m = map(int, hm.split(":"))
    require(0 <= h < 24 and 0 <= m < 60, "invalid time")
    return 60*h + m


def options(meetings):
    """Group all distinct clocks under one math/PIC section number, without assuming a component type."""
    by_key = defaultdict(lambda: defaultdict(list))
    for r in meetings:
        key = r["term"], r["course"], r["section"]
        by_key[key][r["days"], r["start"], r["end"]].append(r)
    for (term, code, section), slots in by_key.items():
        yield {"term": term, "course": code, "section": section,
               "assumption": "all_distinct_times_for_one_section", "verified_link": None,
               "clocks": [{"days": d, "start": a, "end": b, "component": None,
                           "source": rs[0]["source"], "locators": [v["locator"] for v in rs]}
                          for (d, a, b), rs in slots.items()]}


def cs_options():
    """CS 31 is a single fall-only supplemental join. Daytime and label-prefix assumptions stay unverified."""
    from university.policies import quarter
    rows = [r for r in quarter.meetings("ucla.edu") if r["course"] == "COM SCI 31"]
    require(rows and all(r["term"] == "2026-fall" and r["clock_basis"] == "daytime_interpretation" and
                         r["days"] and r["component"] in {"LEC", "DIS"} for r in rows), "CS 31 changed")
    lec = [r for r in rows if r["component"] == "LEC"]
    for dis in rows:
        if dis["component"] != "DIS":
            continue
        matches = [r for r in lec if dis["section"].startswith(r["section"])]
        require(len(matches) == 1, "unknown CS 31 grouping")
        clocks = [{k: row[k] for k in ("section", "source", "component", "days", "start", "end", "clock_basis",
                                       "retrieved")} for row in (matches[0], dis)]
        yield {"term": "2026-fall", "course": dis["course"], "section": matches[0]["section"] + "+" + dis["section"],
               "assumption": "daytime_and_lecture_discussion_prefix_only", "verified_link": None, "clocks": clocks}


def index(meetings):
    by_code = defaultdict(list)
    for opt in [*options(meetings), *cs_options()]:
        by_code[opt["term"], opt["course"]].append(opt)
    for values in by_code.values():
        require(len({r["section"] for r in values}) == len(values), "duplicate choice")
    return by_code


def evaluate(choices, edges=BOUNDARIES):
    """Half-open minutes. Peak, gap and edge costs include only supplied teaching times, no travel allowance."""
    require(0 <= edges[0] < edges[1] <= 24*60, "invalid reference window")
    grid = {d: [] for d in DAYS}
    for opt in choices:
        for slot in opt["clocks"]:
            a, b = _minute(slot["start"]), _minute(slot["end"])
            require(a < b and slot["days"] and set(slot["days"]) <= set(DAYS)
                    and len(set(slot["days"])) == len(slot["days"]), "invalid weekly interval")
            for d in slot["days"]:
                grid[d].append((a, b))
    require(any(grid.values()), "no supplied times")
    span, contact, gap, edge = [], [], [], []
    for day in grid.values():
        day.sort()
        if any(left[1] > right[0] for left, right in zip(day, day[1:])):
            return None
        total = sum(b-a for a, b in day)
        span.append(day[-1][1] - day[0][0] if day else 0)
        contact.append(total)
        gap.append(span[-1] - total)
        edge.append(sum(max(0, min(b, edges[0])-a) + max(0, b-max(a, edges[1])) for a, b in day))
    return {"peak_span": max(span), "weekly_gap": sum(gap), "edge_minutes": sum(edge),
            "observed_minutes": sum(contact), "daily_span": span, "daily_contact": contact, "daily_gap": gap}


def evaluate_all(layers, edges=BOUNDARIES):
    """All nonoverlapping options and componentwise Pareto membership. Keep ties."""
    require(len(layers) >= 2 and all(layers), "need two or more represented courses")
    require(prod(map(len, layers)) <= 10_000, "large scenario")
    accepted = []
    for selected in product(*layers):
        require(len({r["term"] for r in selected}) == 1 and len({r["course"] for r in selected}) == len(layers),
                "incompatible course or term")
        score = evaluate(selected, edges)
        if score is not None:
            accepted.append({"sections": [r["section"] for r in selected], **score})
    values = {tuple(row[k] for k in COSTS) for row in accepted}
    frontier = {v for v in values if not any(u != v and all(a <= b for a, b in zip(u, v)) for u in values)}
    for row in accepted:
        row["pareto"] = tuple(row[k] for k in COSTS) in frontier
    return accepted


def solve(layers, edges=BOUNDARIES):
    matches = evaluate_all(layers, edges)
    total = prod(map(len, layers))
    return {"choices": total, "overlap": total-len(matches), "nonoverlap": len(matches),
            "frontier": [r for r in matches if r["pareto"]],
            "bounds": {k: [min(r[k] for r in matches), max(r[k] for r in matches)] if matches else None
                       for k in COSTS}}
