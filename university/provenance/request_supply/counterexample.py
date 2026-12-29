"""A fully constructed pair of instances. No enrollment facts are imported here."""
from __future__ import annotations

import argparse
from itertools import product
import json
from pathlib import Path

from ...campus import fixtures
from ...campus.audit import audit
from ...campus.protocol import digest, freeze
from ..relocations.review import require

HERE = Path(__file__).resolve().parent
SCENARIOS = ("shared_applicant", "different_applicants")
SEATS = {"A": 20, "B": 1, "C": 1}
PUBLIC_ROSTERS = {"A": list(range(20)), "B": [18], "C": [19]}


def instance(scenario):
    require(scenario in SCENARIOS, "Unknown logical example")
    doc = fixtures.system("request-margins", 20)
    doc["scenario_id"] = scenario
    doc["rooms"] = [fixtures.building("Hall", 20)]
    doc["teachers"] = [fixtures.staff("Teacher", list(SEATS))]
    doc["published"] = {}
    for course, moment in zip(SEATS, ("M1", "T1", "W1"), strict=True):
        doc["courses"].append(fixtures.course(course))
        option = fixtures.option("fixed", moment, "Hall", "Teacher", SEATS[course])
        doc["sections"].append(fixtures.section(course+"1", course, [option], locked="fixed", required=True))
        doc["published"][course+"1"] = "fixed"
    for i in range(20):
        requests = ["A"]
        if i in (0, 18):
            requests.append("B")
        if i in (int(scenario == "different_applicants"), 19):
            requests.append("C")
        doc["students"].append(fixtures.person(f"S{i:02d}", requests))
    return doc


def allocate(doc, b, c):
    """A always fits. For each other class, assign one person or keep the seat empty."""
    assignments = {}
    for i, p in enumerate(doc["students"]):
        choices = {}
        for req in p["requests"]:
            course, = req["courses"]
            if course == "A" or (course == "B" and b == i) or (course == "C" and c == i):
                choices[req["id"]] = [dict(course=course, sections=[course+"1"])]
        assignments[p["id"]] = choices
    return dict(input_hash=digest(doc), open=doc["published"], assignments=assignments)


def observe(doc, assignment):
    """Even the constructed, identified enrollment matrix and every class margin coincide."""
    counts = {c: 0 for c in SEATS}
    rosters = {c: [] for c in SEATS}
    for i, p in enumerate(doc["students"]):
        for req in p["requests"]:
            course, = req["courses"]
            counts[course] += 1
        for choices in assignment["assignments"][p["id"]].values():
            for choice in choices:
                rosters[choice["course"]].append(i)
    require(rosters == PUBLIC_ROSTERS and counts == {"A": 20, "B": 2, "C": 2},
            "Changed constructed observation")
    resources = {k: doc[k] for k in ("rooms", "teachers", "courses", "sections", "patterns", "calendar")}
    return dict(population=len(doc["students"]), rosters=rosters, counts=counts, supply=digest(resources))


def verify(scenario, *, solve=False):
    doc = instance(scenario)
    sealed = freeze(doc)
    fixed = allocate(doc, 18, 19)
    observation = observe(doc, fixed)
    audit_fixed = audit(doc, fixed, sealed)
    require(audit_fixed["valid"] and audit_fixed["N"] == 20 and audit_fixed["required"] == 24
            and audit_fixed["required_met"] == 22, "Invalid common witness")
    need = {c: [i for i, p in enumerate(doc["students"]) if any(
        req["courses"] == [c] for req in p["requests"])] for c in SEATS}
    choices = []
    # A meets on a distinct day, and all three classes fit one qualified instructor.
    # Completing a plan with every missing A seat respects every student's credit limit.
    # Thus this product contains a maximum even if A was initially optional to allocate.
    for b, c in product([None, *need["B"]], [None, *need["C"]]):
        audited = audit(doc, allocate(doc, b, c), sealed)
        require(audited["valid"] and audited["N"] == 20 and not audited["hard_violations"],
                "Invalid enumeration witness")
        lost = (set(need["B"]) - {b}) | (set(need["C"]) - {c})
        require(20-len(lost) == audited["K"], "Mismatch against direct set count")
        choices.append(audited["K"])
    best = max(choices)
    require(best == audit_fixed["K"] == 20 - (1 if set(need["B"]) & set(need["C"]) else 2),
            "Wrong optimal complete count")
    if solve:
        from ...campus.solver import solve as optimize
        result = optimize(doc, mode="coverage", seed=260901, seconds=20, workers=1)
        require(result["status"] == "OPTIMAL", "Solver did not certify the finite construction")
        checked = audit(doc, result["plan"], sealed)
        require(checked["valid"] and checked["N"] == 20 and checked["K"] == best,
                "Independent solver disagrees")
    return dict(scenario=scenario, school_id=doc["school_id"], term=doc["term"], observation=observation,
                original=sealed["demand_hash"], alternatives=len(choices), N=20, K=best, hard_violations=0,
                arithmetic_at_least_95=(100*best >= 95*20), evidence_type="synthetic", pass_95=None)


def verify_pair(*, solve=False):
    a, b = [verify(s, solve=solve) for s in SCENARIOS]
    require(a["observation"] == b["observation"] and a["original"] != b["original"]
            and a["arithmetic_at_least_95"] and not b["arithmetic_at_least_95"],
            "Construction no longer distinguishes completeness")
    return [a, b]


def progress_rows():
    for x in verify_pair():
        yield dict(school_id=x["school_id"], term=x["term"], scenario_id=x["scenario"],
                   run_id="margins-example-v1", evidence_type=x["evidence_type"], N=x["N"], K=x["K"],
                   hard_violations=x["hard_violations"], pass_95=None, status="diagnostic_only",
                   coverage=dict(sum_requests=24, sum_awards=22, variants=x["alternatives"],
                                 demand_hash=x["original"], arithmetic_at_least_95=x["arithmetic_at_least_95"]),
                   blocker="logical_counterexample_only",
                   artifact_path="university/provenance/request_supply/COUNTEREXAMPLE.md")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--solve", action="store_true", help="Also re-solve both documents with CP-SAT")
    args = cli.parse_args()
    print(json.dumps(verify_pair(solve=args.solve), indent=2))
