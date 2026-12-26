"""A two-term, seven-label DMP sensitivity exercise using only published lecture clocks."""
from __future__ import annotations

from collections import defaultdict
from itertools import product

from ...verify import require
from . import curriculum


def _minutes(hhmm):
    h, m = map(int, hhmm.split(":"))
    return h*60+m


def metrics(rows):
    """Sum weekly values across separate term profiles. No cross-term overlaps or idle gaps."""
    terms = defaultdict(list)
    for r in rows:
        terms[r["term"]].append(r)
    out, transitions = [], []
    for term, classes in sorted(terms.items()):
        by_day = defaultdict(list)
        for section in classes:
            for block in section["meetings"]:
                require(not block["single_date"], "dated events require a calendar")
                for day in block["days"]:
                    by_day[day].append((_minutes(block["start"]), _minutes(block["end"]), section["class_id"]))
        loads = {}
        idle = late = 0
        for day, events in by_day.items():
            events.sort()
            loads[day] = sum(b-a for a, b, _ in events)
            late += sum(max(0, b-max(a, 1020)) for a, b, _ in events)
            for (_, b, first), (c, _, second) in zip(events, events[1:]):
                transitions.append({"term": term, "day": day, "a": first, "b": second, "gap": c-b})
                idle += max(0, c-b)
        out.append({"term": term, "class_ids": [r["class_id"] for r in classes],
                    "courses": [r["course"] for r in classes], "units": sum(r["units"] for r in classes),
                    "week_by_day": loads, "weekly_minutes": sum(loads.values()),
                    "idle_minutes": idle, "minutes_after_1700": late})
    return {"terms": out, "transitions": transitions, "min_gap": min((x["gap"] for x in transitions), default=None),
            "objectives": {"peak_week_minutes": max(t["weekly_minutes"] for t in out),
                           "peak_day_minutes": max(max(t["week_by_day"].values()) for t in out),
                           "sum_profile_idle": sum(t["idle_minutes"] for t in out),
                           "sum_profile_after_1700": sum(t["minutes_after_1700"] for t in out)}}


def dmp_choices(rows, guide):
    """Every required label plus the research course, one of the two geometry alternatives.

    Excludes both thesis and open electives. Assumes external prerequisites are already met.
    """
    rules = guide["policy"]["dmp"]["courses"]
    by_course = defaultdict(list)
    for r in rows:
        by_course[r["course"]].append(r)
    out = []
    for geometry in rules["one_of"]:
        labels = rules["required"]+[geometry, rules["research"]]
        for label in labels:
            require(by_course[label] and all(r["component"] == "Lecture" for r in by_course[label]),
                    "recheck components for DMP experiment")
        preparation = {label: curriculum.prior_courses(guide["courses"], label) for label in labels}
        for chosen in product(*(by_course[c] for c in labels)):
            when = {r["course"]: r["term"] for r in chosen}
            if any(when[p] >= when[c] for c in labels for p in preparation[c]["prior"] if p in when):
                continue
            flags = sorted(set(p for c in labels for p in preparation[c]["unlisted_rows"] if p == c))
            assumed = sorted({p for c in labels for p in preparation[c]["prior"]} - set(labels))
            out.append({"id": "v"+str(len(out)+1), "alternative": geometry, "assumed_prior": assumed,
                        "no_matrix_row": flags, "assume_proof_background": True, **metrics(chosen)})
    return out


def frontier(choices, *, break_minutes=0):
    require(type(break_minutes) is int and break_minutes >= 0, "minimum break")
    feasible = [r for r in choices if r["min_gap"] is None or r["min_gap"] >= break_minutes]

    def dominates(a, b):
        x, y = a["objectives"], b["objectives"]
        return all(x[k] <= y[k] for k in y) and any(x[k] < y[k] for k in y)
    return {"break_minutes": break_minutes, "feasible": [c["id"] for c in feasible],
            "pareto": [c["id"] for c in feasible if not any(dominates(other, c) for other in feasible)]}


def run(rows, guide):
    choices = dmp_choices(rows, guide)
    return {"scope": "modeled_subset_no_actual_request_or_year_assignment",
            "terms": ["2026_fall", "2027_spring"], "variants": choices,
            "scenarios": [frontier(choices, break_minutes=m) for m in (0, 15, 16)]}
