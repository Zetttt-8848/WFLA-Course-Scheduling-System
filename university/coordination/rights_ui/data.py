"""Publish only the aggregate margins needed to follow an individual trade-off.

No individual schedules or IDs enter the page. The discovery order of the
schools, overlapping memberships and contingency counts comes from the study.
"""
from __future__ import annotations

from ...baseline.replay import population
from ...campus.protocol import digest
from .. import calendar_routing_study as routing, conditional_groups_study as study
from ..conditional_panel import METHODS
from ..conditional_rights import CRITERIA, REGIMES
from ..study import read

RELEASES = {
    "calendar-routing": "3f6ea6056ecf8f98fb5acfec57bbf46b24052e6ca8fe2aa16284b4013850ae08",
    "calendar-diagnosis": "b944107ef0a7861f53a21f7fb7643f199fc1672afcaa100d7996bd0aa958e9db",
    "conditional-groups": "8734c64cd57e670acbac4adce75722bb078dbd89721b2310c9762e669b748ef5",
}
EXAMPLE = "illinois.edu"
FOCUS = ("major", "Speech & Hearing Science")
AXES = ("campus", "discipline", "major", "year", "major_year")
ROLES = ("student", "instructor")
STATS = ("mean", "median", "p90", "p95")
MEASURES = ("peak", "adjacent_high", "high_same_day", "gap_minutes", "class_minutes", "travel_minutes")
UNMEASURED = {"student": ("homework_minutes",), "instructor": ("prep_minutes", "grading_minutes")}
WHO = ("partial_changed", "partial_exchange", "added_items", "removed_items",
       "gained_mandatory", "lost_mandatory", "full_gained", "full_lost")
UNVERIFIED = dict(N=None, K=None, hard_violations=None, pass_95=None, status="unverified")


def need(ok, why):
    if not ok:
        raise ValueError(why)


def subset(source, keys):
    return {k: source[k] for k in keys}


def _historical(item, role):
    """Exhibit reads reference → control. Routing stored control → reference."""
    old = item["original"]["workload"][role]
    paired = item["difference"]["workload"][role]["population"]
    n = old["N"]
    trends = {}
    for key in MEASURES:
        pair = paired[key]
        need(pair["missing_both_or_either"] == 0 and pair["before"]["n"] == n == pair["after"]["n"],
             "Incomplete paired term measure")
        trends[key] = dict(higher=pair["lower"], lower=pair["higher"])
    missing = {k: n-old["population"][k]["n"] for k in UNMEASURED[role]}
    return dict(n=n, peak=subset(old["population"]["peak"], STATS), trends=trends, missing=missing)


def _conditional(item, role):
    if item is None:
        return None
    raw = item[role]
    n = raw["people"]
    need(raw["peak_after"]["n"] == n and all(raw["term"][k]["compared"] == n for k in MEASURES),
         "Incomplete witness workload")
    trends = {k: subset(raw["term"][k], ("higher", "lower")) for k in MEASURES}
    missing = {k: raw["term"][k]["after_missing"] for k in UNMEASURED[role]}
    return dict(n=n, peak=subset(raw["peak_after"], STATS), trends=trends, missing=missing)


def _plan(raw, control=None):
    roles = {}
    for role in ROLES:
        direct = _conditional(raw["workload"], role)
        historical = _historical(control, role) if control is not None else None
        if direct and historical:
            need(direct == historical, "Control and witness workload directions disagree")
        need(direct or historical, "No paired evidence")
        roles[role] = direct or historical
    return dict(count=raw["counts"], gained=raw["gains"], lost=raw["losses"],
                totals=subset(raw["totals"], CRITERIA), people=subset(raw["people"], WHO),
                fewer_mandatory=raw["criteria"]["mandatory_units"]["down"],
                lower=raw["groups_lower"], higher=raw["groups_higher"], **roles)


def _exact(span):
    need(span["exact"] is True and span["lower"] == span["upper"], "Unresolved bound")
    return dict(maximum=span["upper"], plan=span["witness"])


def _groups(scan, report):
    # Multiple labels can describe the very same membership set. Never index
    # the arrays by the position of a label in the displayed table.
    for g in scan["groups"]:
        i = g["index"]
        yield dict(**subset(g, ("axis", "labels", "index", "K", "N", "H", "target", "raw")),
                   total=_exact(report["A"][i]), others=_exact(report["others"][i]),
                   people=dict(maximum=report["B"][i], plan=report["B_witness"]))


def _school(name, source, diagnosed, result):
    head, key = result["result"], result["school"]
    doc = study.details(result)
    scan, report = doc["scan"], doc["report"]
    identity = source["identity"]
    provenance = identity["provenance"]
    conditions = diagnosed["result"]
    controls = routing.details(source)["evidence"]["controls"]
    need(identity["term"] == "2026-fall" and source["result"]["hard_violations"] == 0
         and source["result"]["pass_95"] is None
         and source["failure"] is None and head["unavailable_controls"] == 0
         and head["attempts"] == head["accepted"] and conditions["budget_ok"]
         and conditions["limits"]["raw_tight"], "Study needs a new presentation")
    plans = {}
    for method in METHODS:
        old = report["controls"][method]
        control = controls.get(method)
        if method != "blind":
            previous = source["result"]["controls"][method]
            need(control["original"]["hard_violations"] == 0 and previous["pass_95"] is None
                 and (previous["K"], previous["losses"], previous["gains"]) ==
                 (old["counts"][0], old["gains"][0], old["losses"][0]), "Reversed routing result")
        need(scan["controls"][method]["observed"] == old["counts"], "Control totals differ")
        plans[method] = _plan(old, control)
        plans[method]["hard_violations"] = (source["result"] if method == "blind"
                                             else control["original"])["hard_violations"]
    for label, trial in report["candidates"].items():
        need(trial["earned"] and trial["hard_violations"] == 0 and trial["pass_95"] is None
             and trial["original"] == trial["scrambled"] and label not in plans, "Invalid trial")
        plans[label] = _plan(trial["effects"])
        plans[label]["hard_violations"] = trial["hard_violations"]
    fixed = {mode: {k: _exact(report["fixed"][mode][k]) for k in CRITERIA} for mode in REGIMES}
    dates = dict(**subset(identity["calendar"], ("first", "last")),
                 system=provenance["calendar_system"], inferred_end=provenance["end_assumed"],
                 templates=len(provenance["templates"]),
                 assumed=sum(t["origin"] == "assumed" for t in provenance["templates"]))
    return dict(name=name, school=key, split=head["split"], dates=dates,
                reference=subset(source["result"], ("choice_total", "first_choices", "approved_alternatives",
                                                     "required", "required_met", "teachers_used", "open_count")),
                summary=subset(head, ("N", "old_verified_K", "target", "raw", "nominal", "below",
                                      "A_can_gain", "A_new_targets", "others_can_gain", "attempts")),
                statuses=conditions["statuses"], reasons=conditions["reasons_exclusive"],
                capacity=conditions["raw_capacity_limits"], groups=list(_groups(scan, report)),
                plans=plans, fixed=fixed, official=UNVERIFIED.copy(), evidence_type="synthetic")


def build():
    initial, diagnosis = study.sources()
    archive = read(study.ARCHIVE)
    study.validate(archive, (initial, diagnosis))
    sources = (initial, diagnosis, archive)
    need([digest(x) for x in sources] == list(RELEASES.values()), "Unexpected source release")
    names = {s["domain"]: s["en"] for s in population()}
    schools = {}
    for original, issues, item in zip(*(s["results"] for s in sources), strict=True):
        key = item["school"]
        need(key not in schools and key in names, "Duplicated or unknown school")
        schools[key] = _school(names[key], original, issues, item)
    result = dict(schools=schools, releases=RELEASES.copy(), default=EXAMPLE, focus=list(FOCUS),
                  methods=list(METHODS), criteria=list(CRITERIA), regimes=list(REGIMES),
                  term="2026-fall", evidence_type="synthetic", pass_95=None)
    verify(result)
    return result


def _check_workload(view, counts):
    need(view["n"] == counts and set(view["trends"]) == set(MEASURES), "Workload population changed")
    need(all(0 <= missing <= counts for missing in view["missing"].values()), "Missingness out of range")
    need(0 <= view["peak"]["median"] <= view["peak"]["p90"] <= view["peak"]["p95"]
         and view["peak"]["mean"] >= 0, "Inconsistent load distribution")
    for metric in view["trends"].values():
        need(0 <= metric["lower"] <= counts - metric["higher"] <= counts, "Invalid paired counts")


def _check_group(g, rows, plans, ref):
    n, k, j = g["N"], g["K"], g["index"]
    need(n > 0 and k == ref["count"][j] and 0 <= k <= g["H"] <= n
         and g["target"] == (95*n+99)//100, "Wrong group or cutoff")
    for plan in plans.values():
        gained, lost, count = (plan[key][j] for key in ("gained", "lost", "count"))
        need(k + gained - lost == count and 0 <= gained <= n-k and 0 <= lost <= k
             and count <= g["H"], "Wrong gain or loss direction")
        if plan["count"][0] == ref["count"][0]:
            need(count <= g["total"]["maximum"], "Exceeds the exact group ceiling")
    for key in ("total", "people", "others"):
        choice = g[key]
        trial = plans[choice["plan"]]
        need(k <= choice["maximum"] == trial["count"][j] <= g["total"]["maximum"] <= g["H"]
             and trial["count"][0] == ref["count"][0], "Maximum lacks a matching timetable")
        if key == "people":
            need(choice["maximum"] == k and trial is ref, "Full awards unprotected")
        if key == "others":
            need(all(trial["count"][r["index"]] >= r["K"] for r in rows if r["index"] != j),
                 "Another group would lose")


def _check_fixed(item, ref):
    need(set(item["fixed"]) == set(REGIMES), "A fixed-grid policy is missing")
    for mode, bounds in item["fixed"].items():
        need(set(bounds) == set(CRITERIA), "Dropped academic outcome")
        for criterion, decision in bounds.items():
            key = decision["plan"]
            trial = item["plans"][key]
            need((key == "blind" or key.startswith(mode+"-"))
                 and trial["totals"][criterion] == decision["maximum"] >= ref["totals"][criterion]
                 and not trial["fewer_mandatory"]
                 and not any(trial["gained"]) and not any(trial["lost"]), "Invalid fixed-grid witness")
            if mode.startswith("P"):
                need(trial["people"]["removed_items"] == 0, "Removed a protected item")
            if mode.endswith("+"):
                need(not any(trial[role]["trends"]["peak"]["higher"] for role in ROLES),
                     "Student or instructor peak increased under protection")


def verify(data):
    names = {s["domain"]: s["en"] for s in population()}
    need(data["releases"] == RELEASES and data["pass_95"] is None
         and data["term"] == "2026-fall" and data["evidence_type"] == "synthetic"
         and set(data["schools"]) == set(names) and data["default"] == EXAMPLE
         and data["focus"] == list(FOCUS) and data["methods"] == list(METHODS)
         and data["regimes"] == list(REGIMES) and data["criteria"] == list(CRITERIA),
         "Coverage or provenance changed")
    for domain, item in data["schools"].items():
        need(item["school"] == domain and item["official"] == UNVERIFIED
             and item["evidence_type"] == "synthetic" and item["name"] == names[domain],
             "Official outcome or school altered")
        rows, plans, head = item["groups"], item["plans"], item["summary"]
        all_people, *groups = rows
        ref = plans["blind"]
        reference = item["reference"]
        need(reference["first_choices"] == ref["totals"]["first_choice_units"] and
             reference["approved_alternatives"] + reference["first_choices"] == ref["totals"]["request_units"]
             and reference["required_met"] == ref["totals"]["mandatory_units"],
             "Reference academic counts disagree with the calendar audit")
        n, k = head["N"], head["old_verified_K"]
        need(all_people["index"] == 0 and all_people["axis"] == "overall" and all_people["N"] == n
             and all_people["target"] == head["target"] and k == head["raw"] == all_people["K"]
             and sum(item["statuses"].values()) == n and item["statuses"]["complete"] == k
             and item["statuses"]["unresolved"] == 0, "Changed roster totals")
        signatures = {(g["axis"], *g["labels"]) for g in groups}
        need(len(groups) == head["nominal"] == len(signatures) and {x[0] for x in signatures} == set(AXES)
             and sum(g["K"] < g["target"] for g in groups) == head["below"]
             and sum(g["total"]["maximum"] > g["K"] for g in groups) == head["A_can_gain"]
             and sum(g["others"]["maximum"] > g["K"] for g in groups) == head["others_can_gain"],
             "Changed subgroup labels or limits")
        num = len({g["index"] for g in rows})
        need({g["index"] for g in rows} == set(range(num)) and set(METHODS) <= plans.keys()
             and len(plans) == len(METHODS)+head["attempts"], "Missing plan or membership")
        for plan in plans.values():
            totals = plan["totals"]
            need(plan["hard_violations"] == 0 and
                 0 <= totals["first_choice_units"] <= totals["request_units"] <= reference["choice_total"]
                 and 0 <= totals["mandatory_units"] <= min(totals["request_units"], reference["required"]),
                 "Mismatched academic totals or synthetic violations")
            need(all(len(plan[key]) == num for key in ("count", "gained", "lost"))
                 and plan["people"]["full_lost"] == plan["lost"][0]
                 and plan["people"]["full_gained"] == plan["gained"][0]
                 and plan["lower"] == sum(plan["count"][r["index"]] < r["K"] for r in groups)
                 and plan["higher"] == sum(plan["count"][r["index"]] > r["K"] for r in groups)
                 and plan["count"][0] <= k, "Incorrect group or movement counts")
            for role in ROLES:
                _check_workload(plan[role], n if role == "student" else ref["instructor"]["n"])
            for axis in ("campus", "discipline", "year"):
                cells = [g for g in groups if g["axis"] == axis]
                need(sum(g["N"] for g in cells) == n and all(
                    sum(plan[key][g["index"]] for g in cells) == plan[key][0]
                    for key in ("count", "gained", "lost")), "Broken roster partition")
        for row in rows:
            _check_group(row, rows, plans, ref)
        _check_fixed(item, ref)
    return len(names)
