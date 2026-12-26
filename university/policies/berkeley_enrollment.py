"""Fall 2026 EECS enrollment evidence and conditional weekly component combinations."""
from __future__ import annotations

from collections import defaultdict
from copy import deepcopy
from itertools import combinations, product
import json

from . import berkeley_joint, berkeley_space

# Explicitly marked 999-series components. Other 999s remain unresolved.
STAFF_ASSIGN = {
    "ELENG 64": ("DIS", "LAB"), "ELENG 66": ("DIS", "LAB"), "ELENG 120": ("REC",),
    "EECS C106A": ("DIS", "LAB"), "EECS 126": ("DIS",), "EECS 127": ("DIS",),
    "EECS 151": ("DIS",), "EECS 183": ("DIS",),
}
ROOTS = (*STAFF_ASSIGN, "COMPSCI 180")
LAB_OPTIONS = ("EECS 151LA", "EECS 151LB")
COREQ = ("COMPSCI C182", "COMPSCI 189")
EE_MAJORS = ["EECS", "ECE", "CS"]
COE = EE_MAJORS + ["other_COE"]
GRAD_PRIORITY = ["EECS_PhD", "CS_PhD", "EECS_MEng"]
CS = {
    # Conflict, recording and alternate exam policies are separate, as printed.
    "10": ("allow", True, "offered"),
    "61A": ("allow", True, "offered"),
    "61B": ("allow", True, None),
    "61C": ("allow", True, "offered"),
    "70": (None, True, None),
    "160": ("forbid", False, "no_final_required_rrr_showcase"),
    "161": ("other_course_must_offer_alternate_final", True, "not_planned"),
    "162": (None, True, None),
    "164": ("forbid", True, "none"),
    "168": ("allow", None, "alternate_exams"),
    "170": ("forbid", True, "none"),
    "171": ("forbid", True, "none"),
    "180": ("forbid", False, "none"),
    "C182": ("no_alternate_exam_needed", "not_guaranteed", "none"),
    "186": ("allow", True, "one_after_main_except_accommodations"),
    "188": ("allow", True, "undecided"),
    "189": ("forbid", True, "none"),
}
ARCH = {
    "COMPSCI 160": dict(section_attendance="required", rrr_showcase="required_time_unknown"),
    "COMPSCI 170": dict(conflict_rule_from="2026-07-07"),
    "COMPSCI 180": dict(prerequisites=[["COMPSCI 61B"], ["MATH 53"],
                          ["MATH 54", "MATH 56", "MATH 110", "ELENG 66"]],
                          concurrent_any=list(COREQ), enforcement="instructor_check_before_classes"),
    "COMPSCI C182": dict(lecture_and_discussion_attendance="possibly_required",
                         alternate_midterms_or_quizzes=False),
    "COMPSCI 186": dict(prerequisite_enforcement="not_enforced_fall_2026"),
    "COMPSCI 188": dict(undergraduate_waitlist="all_berkeley_undergraduates",
                         general_seat_release="first_class_day_waitlist_order"),
    "EECS 183": dict(required_any_as_printed=["CS 182", "CS 188", "CS 189"], minimum_grade="A-",
                     neural_network_familiarity=True),
    "ELENG 113": dict(prerequisites=[["ELENG 105", "ELENG 108"]], enforcement="required_to_remain"),
    "ELENG 143": dict(physics_expression_as_printed="7B or 5B,BL",
                      enforcement="required_review_second_branch", mandatory_training_first_weeks=2),
    "EECS C106A": dict(enforcement="prerequisite_checks_adjustment_through_add_drop"),
}


def _rules():
    """Prerequisites are AND across groups and OR within each group, unless raw."""
    data = defaultdict(dict)
    for course, kinds in STAFF_ASSIGN.items():
        data[course].update(staff_assigned_components=list(kinds),
                            initial_action="waitlist" if course == "EECS 151" else "enroll")
    for number, (conflict, recording, alternate) in CS.items():
        data["COMPSCI "+number].update(conflicts=conflict, recorded=recording, alternate_final=alternate)
    for course, fields in ARCH.items():
        data[course].update(deepcopy(fields))
    for course in ("ELENG 64", "ELENG 66"):
        data[course].update(prerequisites=[["MATH 54", "PHYSICS 89"]],
                            enforcement="required_for_enrollment", group_expiry="adjustment")
    for course in ("EECS C106A", "ELENG 143"):
        data[course].update(phase12_open=EE_MAJORS.copy(), adjustment="other_COE",
                            non_COE_enroll_or_waitlist=False, review_ambiguous_CS_affiliation=True)
    for course in ("EECS 126", "EECS 127", "EECS 149", "EECS 183", "EECS C128", "EECS C191A",
                   "ELENG 105", "ELENG 113", "ELENG 118", "ELENG 120", "ELENG 140", "ELENG 147"):
        data[course].update(phase12_open=COE.copy(), adjustment="remaining")
    data["EECS 151"].update(priority_majors=EE_MAJORS.copy(), catalog_prerequisites=[
        ["ELENG 66"], ["ELENG 64"]])
    for course in ("EECS 251A", "EECS 251LA", "EECS 251LB"):
        data[course].update(phase12_priority=GRAD_PRIORITY.copy(), adjustment="except_non_EECS_MEng")
    data["EECS C206A"].update(staff_assigned_components=["DIS", "LAB"], initial_action="enroll",
        phase12_open=["EECS_MEng", "EECS_grad", "CS_grad"], adjustment="other_COE",
        non_EECS_MEng_enroll_or_waitlist=False)
    data["EECS 227AT"].update(staff_assigned_components=["DIS"], initial_action="enroll",
        phase12_open=["EECS_grad", "EECS_MEng"], adjustment="remaining")
    data["EECS 283A"].update(staff_assigned_components=["DIS"], initial_action="enroll",
        phase12_open=["EECS_grad", "CS_grad", "EECS_MEng"], adjustment="non_EECS_grad",
        non_EECS_MEng_enroll_or_waitlist=False)
    for course in ("EECS 151", "EECS 251A"):
        data[course].update(staff_assigned_components=["DIS"], initial_action="waitlist",
             alternate_final="none", needs_confirmed_lab=True, lecture_enrollment_stage="adjustment",
             lab_families=["151LA/251LA", "151LB/251LB"])
    for course in (*LAB_OPTIONS, "EECS 251LA", "EECS 251LB"):
        data[course].update(concurrent_lecture_unless_previously_taken="151/251A",
                            noncompliance_drop=True, waitlist_wording_requires_review=True)
    for course in LAB_OPTIONS:
        pre = [["COMPSCI 61C"], ["ELENG 66"], ["ELENG 64"]]
        if course.endswith("LA"):
            data[course].update(catalog_prerequisites=pre + [["ELENG 105"]],
                                phase12_open=["EECS", "CS", "other_COE"], adjustment="remaining")
        else:
            data[course].update(catalog_prerequisites=pre, recommended=["ELENG 105"],
                                phase12_open=COE.copy(), adjustment="remaining")
    return data


def rules():
    """Partial affirmative evidence only. Missing policies may still apply."""
    courses = {row["course"]: row for row in berkeley_joint.coverage()}
    for course, values in sorted(_rules().items()):
        row = courses[course]
        if not row["aligned_ccns"] or row["indexed_only"]:
            raise ValueError("Missing Fall 2026 schedule for cited rule")
        yield dict(course=course, term="2026-fall", checked=berkeley_space.CHECKED,
                   source=row["url"], display_ccns=row["aligned_ccns"], conditions=values,
                   approved=None, actual_available=None)


def supplements():
    """Friday lab only in the note. Preserve the printed lecture end and the note separately."""
    item, = (row for row in berkeley_joint.listings() if row["display"] == "EE 194/290-6")
    if {m["ccn"] for m in item["members"]} != {"19263", "19270"}:
        raise ValueError("Review BWRC CCNs")
    return dict(display=item["display"], ccns=["19263", "19270"], sources=item["sources"],
                required_consent="instructor", tapeout="previous_term_or_planned_next",
                lecture_schedule=item["meetings"], lecture_note=["F", "14:00", "16:00", "BWRC"],
                lab_note=["F", "16:00", "17:00", "BWRC"], lab_ccn=None,
                confirmed_room=None, dates=None, permission=None)


def tentative():
    """Specific dates in a tentative note. The timetable remains unresolved."""
    item, = (row for row in berkeley_joint.listings() if row["display"] == "EE 375")
    member, = item["members"]
    if member["ccn"] != "29263" or item["meetings"]:
        raise ValueError("Review EE 375 before using the supplemental schedule")
    for month_day, day in (("08-27", "R"), ("08-28", "F"), ("09-01", "T"), ("09-03", "R"),
                           ("09-04", "F"), ("09-08", "T"), ("11-17", "T")):
        last = month_day == "11-17"
        yield dict(course="ELENG 375", ccn=member["ccn"], date="2026-"+month_day, day=day,
                   room="Cory 540AB", raw="5-7pm" if last else "5-8:30pm",
                   start_candidate="17:00", end="19:00" if last else "20:30",
                   status="tentative", attendance="required", source=item["sources"][0]["url"],
                   usable_by_default=False, confirmed_time=None)


def _index():
    rows = defaultdict(list)
    for m in berkeley_space.meetings():
        rows[m["course"], m["component"]].append(m)
    return rows


def markers():
    """A registration task from the departmental note. Do not treat as a meeting."""
    rows = _index()
    for course, rule in _rules().items():
        for kind in rule.get("staff_assigned_components", ()):
            records = rows[course, kind]
            mark, = (r for r in records if r["state"] == "review_999")
            if mark["section"] != ("999L" if kind == "LAB" else "999"):
                raise ValueError("Unrecognized placeholder identifier")
            yield dict(course=course, marker=mark["ccn"], component=kind, section=mark["section"],
                       action=rule["initial_action"], time=None, actual_assignment=None, candidates=sorted(
                           {r["ccn"] for r in records if r["state"] == "timed"}))


def nominal_limits():
    """Distinct CCNs within a type. Do not add markers or treat totals as usable capacity."""
    parents, values = {}, defaultdict(dict)
    for m in berkeley_space.meetings():
        if not m["search"]:
            continue
        obs = m["search"]
        if obs["parent"] == m["ccn"]:
            parents[m["ccn"]] = (m["course"], obs["limit"])
            continue
        bucket = values[obs["parent"], m["component"]]
        entry = dict(state=m["state"], limit=obs["limit"], source=obs["source"])
        if bucket.setdefault(m["ccn"], entry) != entry:
            raise ValueError("Multipart section counts differ")
    for (parent, kind), bucket in sorted(values.items()):
        course, limit = parents[parent]
        timed = [r["limit"] for r in bucket.values() if r["state"] == "timed"]
        yield dict(course=course, parent=parent, lecture_limit=limit, kind=kind,
                   children=bucket, distinct_timed=len(timed), sum_timed_limits=sum(timed),
                   below_lecture_limit=sum(timed) < limit, teaching_capacity=None,
                   flagged_registration_ids=[k for k, r in bucket.items() if r["state"] == "review_999"])


def _screen(rows, root):
    if root not in ROOTS:
        raise ValueError("Unreviewed weekly course menu")

    def possible(course, kind):
        vals = [r for r in rows[course, kind] if r["state"] == "timed"]
        if not vals or len({r["ccn"] for r in vals}) != len(vals) or not all(
                r["days"] and r["start"] and r["end"] for r in vals):
            raise ValueError("Review unresolved or multipart attendance choice")
        return vals

    main = [possible(root, "LEC")]
    main.extend(possible(root, kind) for kind in STAFF_ASSIGN.get(root, ()))
    paths = [(root, main)]
    if root == "EECS 151":
        paths = [(course, main + [possible(course, "LAB")]) for course in LAB_OPTIONS]
    if root == "COMPSCI 180":
        paths = [(course, main + [possible(root, "DIS"), possible(course, "LEC"), possible(course, "DIS")])
                 for course in COREQ]
    for branch, path in paths:
        for choice in product(*path):
            collisions = []
            for a, b in combinations(choice, 2):
                common = "".join(d for d in a["days"] if d in b["days"])
                if common and a["start"] < b["end"] and b["start"] < a["end"]:
                    collisions.append([a["ccn"], b["ccn"], common])
            yield dict(root=root, branch=branch, ccns=[r["ccn"] for r in choice],
                       reported_zero_limit=[r["ccn"] for r in choice if r["search"] and
                                            r["search"]["limit"] == 0],
                       missing_room=[r["ccn"] for r in choice if not r["room"]],
                       missing_limit=[r["ccn"] for r in choice if r["search"] is None],
                       weekly_intersections=collisions, authorized_combination=None,
                       confirmed_joint_dates=None, guaranteed_places=None)


def weekly_choices(root):
    """Exactly one named component of each modeled type. No placeholder or inferred room."""
    yield from _screen(_index(), root)


def summary():
    rows = _index()
    by_root = {}
    for root in ROOTS:
        candidates = list(_screen(rows, root))
        by_root[root] = dict(candidates=len(candidates),
            weekly_disjoint=sum(not r["weekly_intersections"] for r in candidates),
            all_limits_observed=sum(not r["missing_limit"] for r in candidates),
            all_rooms_named=sum(not r["missing_room"] for r in candidates))
    limits = list(nominal_limits())
    return dict(checked=berkeley_space.CHECKED, rules=len(list(rules())),
                supplemental_lab_ccns=supplements()["ccns"], tentative_dates=len(list(tentative())),
                component_comparisons=len(limits),
                sums_below_lecture_limit=sum(r["below_lecture_limit"] for r in limits),
                explicit_markers=len(list(markers())), root_menus=by_root,
                total=sum(v["candidates"] for v in by_root.values()),
                weekly_disjoint=sum(v["weekly_disjoint"] for v in by_root.values()),
                authorized_combinations=None, population=None)


def progress_rows():
    yield dict(school_id="berkeley.edu", term="2026-fall", scenario_id="eecs_term_enrollment_rules",
               run_id="berkeley-enrollment-v1-20261226", evidence_type="real_partial", status="reference_only",
               blocker="weekly_menus_not_enrollment_authority_or_student_choice",
               artifact_path="university/policies/BERKELEY_ENROLLMENT.md", coverage=summary())


if __name__ == "__main__":
    print(json.dumps(summary(), indent=2))
