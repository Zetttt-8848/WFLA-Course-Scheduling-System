"""Fall 2026 Berkeley Economics. Pure seat-count bounds under one discussion closure."""
from __future__ import annotations

import argparse
import json

from ..common import check, digest
from . import berkeley_econ_current as source
from .audit import read

FILE = "berkeley_econ_bounds.json"


def _grouped(rows):
    for lecture in rows:
        if lecture["component"] == "LEC":
            group = [r for r in rows if r["parent"] == lecture["ccn"] and r["component"] == "DIS"]
            yield lecture, sorted(group, key=lambda r: r["ccn"])


def _inputs(children, key):
    return {r["ccn"]: r["displayed"][key] for r in children}


def _dated(row):
    return all(m["first"] and m["last"] for m in row["meetings"])


def _facts(parent, children):
    p = parent["displayed"]
    totals = {k: sum(r["displayed"][k] for r in children) for k in p} if children else None
    unknown = [r["ccn"] for r in children if not _dated(r)]
    return {"course": parent["course"], "lecture_ccn": parent["ccn"], "lecture": p,
            "lecture_dates_checked": _dated(parent),
            "discussion_count": len(children), "discussion": totals,
            "discussion_minus_lecture": None if not totals else {k: totals[k]-p[k] for k in p},
            "discussion_dates_unknown": unknown,
            "discussion_enrollments_dates_unknown": sum(r["displayed"]["enrolled"]
                                                         for r in children if not _dated(r))}


def _plan(enrolled, limits, lecture_limit, closed=None, protect=False):
    """Preserve as many own-section positions as possible, then route spare capacity."""
    keys = sorted(enrolled)
    total = sum(enrolled.values())
    active = [i for i in keys if i != closed]
    caps = {i: max(limits[i], enrolled[i]) if protect else limits[i] for i in active}
    cap = min(sum(caps.values()), max(total, lecture_limit) if protect else lecture_limit)
    budget = min(total, cap)
    left = dict(enrolled)
    kept = 0
    for i in active:
        stay = min(left[i], caps[i], budget)
        kept += stay
        left[i] -= stay
        caps[i] -= stay
        budget -= stay
    transfers = []
    for origin in sorted(keys, key=lambda i: (i != closed, i)):
        for dest in active:
            if not left[origin] or not budget:
                break
            n = min(left[origin], caps[dest], budget)
            if n:
                transfers.append([origin, dest, n])
                left[origin] -= n
                caps[dest] -= n
                budget -= n
    gap = sum(left.values())
    return {"retained": total-gap, "unchanged": kept, "moved": total-gap-kept,
            "deficit": gap, "moves": transfers, "unplaced": {i: n for i, n in left.items() if n}}


def _metadata():
    return {"school_id": "berkeley.edu", "term": "Fall 2026", "evidence_type": "public_simulation",
            "input_sha256": {k: digest(read(k)) for k in (source.FILE, source.CHECKS)},
            "unit": "lecture_registration_instances", "single_closure_per_scenario": True,
            "actual_unavailability": None, "actual_joint_enrollment": None, "actual_recoveries": None}


def collect():
    courses = []
    outages = []
    for p, kids in _grouped(source.class_rows()):
        lecture = p["displayed"]
        en, cap = _inputs(kids, "enrolled"), _inputs(kids, "limit")
        limit = lecture["limit"]
        joint = min(limit, sum(cap.values())) if kids else limit
        # Absence of a linked panel is not evidence about other activities.
        base = _plan(en, cap, limit) if kids else None
        courses.append({**_facts(p, kids), "joint_limit": joint,
                        "retained": min(joint, lecture["enrolled"]),
                        "deficit": max(0, lecture["enrolled"]-joint), "open_plan": base})
        for i in en:
            strict = _plan(en, cap, limit, i)
            saved = _plan(en, cap, limit, i, True)
            outages.append({"course": p["course"], "lecture_ccn": p["ccn"], "closed_ccn": i,
                            "affected": en[i], "remaining_discussion_limit": sum(cap.values())-cap[i],
                            "strict": strict, "additional_deficit": strict["deficit"]-base["deficit"],
                            "protect_existing": saved})
    return {**_metadata(), "courses": courses, "outages": outages}


def _verify_plan(plan, enrolled, limits, lecture_limit, closed=None, protect=False):
    """Decode an aggregate witness. Independently test the cut and diagonal bounds."""
    total = sum(enrolled.values())
    surviving = set(limits)-{closed}
    unplaced = plan["unplaced"]
    moves = plan["moves"]
    check(isinstance(unplaced, dict) and isinstance(moves, list), "Flow structure")
    check(all(i in enrolled and type(n) is int and n > 0 for i, n in unplaced.items()), "Deficit cells")
    diag = {i: n-unplaced.get(i, 0) for i, n in enrolled.items()}
    incoming = {i: 0 for i in enrolled}
    arcs = set()
    for origin, target, n in moves:
        check(origin in enrolled and target in surviving and origin != target and
              type(n) is int and n > 0 and (origin, target) not in arcs, "Invalid discussion transition")
        arcs.add((origin, target))
        diag[origin] -= n
        incoming[target] += n
    for i, n in diag.items():
        check(n >= 0, "Original registrations exhausted")
        if i == closed:
            check(n == 0, "Closed class still occupied")
        elif protect:
            check(n == enrolled[i] and incoming[i] <= max(0, limits[i]-n), "Affected-only protection")
        else:
            check(n+incoming[i] <= limits[i], "Displayed limit exceeded")
    actual = sum(diag.values())+sum(incoming.values())
    check(actual+sum(unplaced.values()) == total, "Conservation")
    if protect:
        released = enrolled[closed]
        vacant = sum(max(0, limits[i]-enrolled[i]) for i in surviving)
        upper = total-released + min(released, vacant)
        static = total-released
    else:
        upper = min(total, lecture_limit, sum(limits[i] for i in surviving))
        static = min(upper, sum(min(enrolled[i], limits[i]) for i in surviving))
    check(actual == upper and sum(diag.values()) == static, "Suboptimal coverage or excessive moves")
    check(digest(plan) == digest({"retained": actual, "unchanged": static, "moved": actual-static,
                                 "deficit": total-actual, "moves": moves, "unplaced": unplaced}), "Plan report")

def validate(d):
    check(digest({k: v for k, v in d.items() if k not in ("courses", "outages")}) == digest(_metadata()),
          "Snapshot or model metadata changed")
    courses = {x["lecture_ccn"]: x for x in d["courses"]}
    outages = {x["closed_ccn"]: x for x in d["outages"]}
    check(len(courses) == len(d["courses"]) == 27 and len(outages) == len(d["outages"]) == 173,
          "Missing or duplicate sections")
    for p, kids in _grouped(source.class_rows()):
        lec = p["ccn"]
        row = courses[lec]
        cap = p["displayed"]["limit"]
        total = p["displayed"]["enrolled"]
        en, limits = _inputs(kids, "enrolled"), _inputs(kids, "limit")
        joint = min(cap, sum(limits.values())) if kids else cap
        gap = max(0, total-joint)
        if kids:
            check(total == sum(en.values()), "Parent-child balance")
            _verify_plan(row["open_plan"], en, limits, cap)
        else:
            check(row["open_plan"] is None, "No associated discussion")
        check(digest(row) == digest({**_facts(p, kids), "joint_limit": joint, "retained": total-gap,
                                     "deficit": gap, "open_plan": row["open_plan"]}), "Course report")
        for i in en:
            r = outages[i]
            _verify_plan(r["strict"], en, limits, cap, i)
            _verify_plan(r["protect_existing"], en, limits, cap, i, True)
            remaining = sum(v for k, v in limits.items() if k != i)
            check(digest(r) == digest({"course": p["course"], "lecture_ccn": lec, "closed_ccn": i,
                                       "remaining_discussion_limit": remaining, "affected": en[i],
                                       "strict": r["strict"], "protect_existing": r["protect_existing"],
                                       "additional_deficit": max(gap, total-remaining)-gap}), "Closure report")
    linked = [c for c in courses.values() if c["discussion"] is not None]
    check(sum(r["affected"] for r in outages.values()) ==
          sum(c["lecture"]["enrolled"] for c in linked) == 4507, "Affected denominator")
    return [{"term": d["term"], "lectures": len(courses), "linked_lectures": len(linked),
             "lecture_enrolled": sum(c["lecture"]["enrolled"] for c in courses.values()),
             "lecture_limits": sum(c["lecture"]["limit"] for c in courses.values()),
             "linked_lecture_limits": sum(c["lecture"]["limit"] for c in linked),
             "discussion_limits": sum(c["discussion"]["limit"] for c in linked),
             "joint_limit": sum(c["joint_limit"] for c in courses.values()),
             "linked_joint_limit": sum(c["joint_limit"] for c in linked),
             "strict_open_retained": sum(c["retained"] for c in courses.values()),
             "strict_open_deficit": sum(c["deficit"] for c in courses.values()),
             "strict_open_moved": sum(c["open_plan"]["moved"] for c in linked),
             "unknown_discussion_dates": sum(len(c["discussion_dates_unknown"]) for c in linked),
             "unknown_discussion_date_enrollments": sum(c["discussion_enrollments_dates_unknown"] for c in linked),
             "independent_closures": len(outages),
             "strict_all_kept_cases": sum(r["strict"]["deficit"] == 0 for r in outages.values()),
             "strict_no_added_loss_cases": sum(r["additional_deficit"] == 0 for r in outages.values()),
             "strict_worst_deficit": max(r["strict"]["deficit"] for r in outages.values()),
             "strict_sum_of_case_deficits": sum(r["strict"]["deficit"] for r in outages.values()),
             "strict_sum_of_case_added_deficits": sum(r["additional_deficit"] for r in outages.values()),
             "protected_all_kept_cases": sum(r["protect_existing"]["deficit"] == 0 for r in outages.values()),
             "protected_sum_of_case_deficits": sum(r["protect_existing"]["deficit"] for r in outages.values()),
             "affected_sum_over_separate_cases": sum(r["affected"] for r in outages.values()),
             "protected_reassigned_sum_over_separate_cases": sum(r["protect_existing"]["moved"]
                                                                   for r in outages.values())}]


def _validated():
    d = read(FILE)
    validate(d)
    return d


def course_rows():
    return _validated()["courses"]


def cases():
    return _validated()["outages"]


def progress_rows():
    summary = validate(read(FILE))[0]
    yield {"school_id": "berkeley.edu", "term": summary.pop("term"),
           "scenario_id": "berkeley_econ_single_discussion_upper_bounds",
           "run_id": "single-discussion-closure-v1", "evidence_type": "public_simulation",
           "status": "reference_only", "coverage": summary,
           "blocker": "seats_only_no_time_room_eligibility_shared_pool_or_individual_claims",
           "artifact_path": "university/census/faculty_detail/extension/" + FILE}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "replay"))
    args = parser.parse_args()
    published = read(FILE)
    result = validate(published)[0]
    if args.mode == "replay":
        check(digest(collect()) == digest(published), "Non-reproducible aggregate witness")
    print(json.dumps(result))


if __name__ == "__main__":
    main()
