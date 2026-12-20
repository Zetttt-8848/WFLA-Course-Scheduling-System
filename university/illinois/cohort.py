"""One scenario profile per selected program. Program rows do not identify people."""
from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path

from ..campus.protocol import digest

HERE = Path(__file__).resolve().parent
SCHOOL = "illinois.edu"
TERM = "2026-fall"
DEMO = ("B.S. CS + Advertising", "B.S. CS + Chemistry", "B.S. CS + Economics")


def read(name):
    return json.loads((HERE / name).read_text(encoding="utf8"))


def lines(name):
    with (HERE / name).open(encoding="utf8") as f:
        return [json.loads(x) for x in f if x.strip()]


def inputs():
    raw = read("../census/margins.json")
    tables = [x for x in raw if x["school_id"] == SCHOOL and x["term"] == TERM
              and x["measure"] == "program_enrollments"]
    cs, = [x for x in tables if x["scope"] == "CS + X"]
    ds, = [x for x in tables if x["scope"] == "X + DS"]
    plans = read("programs.json")
    rules = read("rules.json")
    weights = {k: n for k, (n,) in cs["rows"].items()}
    if (cs["usable_as_observed_margin"] is not True or cs["balance"]["gap"] != 0 or
            cs["balance"]["reported"] != sum(weights.values()) or len(weights) != 17 or
            any(type(n) is not int or n <= 0 for n in weights.values()) or
            plans["edition"] != "2026–2027" or rules["term"] != TERM):
        raise ValueError("CS enrollment margin, rules or catalog mismatch")
    programs = {x["program"]: x for x in plans["programs"]}
    if (len(programs) != len(plans["programs"]) or set(programs) != set(weights)
            or len({x["url"] for x in programs.values()}) != len(programs)):
        raise ValueError("Every enrollment label must match one distinct curriculum")
    checked = {r["url"]: r["program_id"] for r in lines("../catalogs/programs/illinois.edu.jsonl")
               if r["kind"] == "degree" and r["status"] == "verified_listing"}
    for row in programs.values():
        row["program_id"] = checked[row["url"]]
        if sum(n for _, n in row["entries"]) != row["hours"]:
            raise ValueError("Sample semester credits do not reconcile")
    # The CS grid is also available as a separate row-level extract in this repository.
    grid, = [r for r in lines("../catalogs/plans/illinois.edu-01.jsonl")
             if r["url"] == programs["B.S. in Computer Science"]["url"]]
    term, = [p for t in grid["plans"] for p in t["periods"] if
             p["year"] == "Second Year" and p["term"] == "First Semester"]
    if [[x[4], int(x[2])] for x in term["cells"]] != programs["B.S. in Computer Science"]["entries"]:
        raise ValueError("CS sample differs from the checked grid")
    enrollment = {
        "source": read("../census/margin_sources.json")["siebel"],
        "cs_programs": cs["balance"], "cs_measure": cs["use_limit"],
        "excluded_x_ds": dict(**ds["balance"], use="excluded", note=ds["use_limit"]),
        "school_context_only": rules["context"], "unique_students_in_cs_programs": None,
        "actual_third_term_headcount": None,
    }
    return weights, programs, rules["courses"], enrollment, digest([plans, rules, cs, ds])


def apportion(weights, divisor):
    """Round the total half up, then allocate largest fractional remainders."""
    if type(divisor) is not int or divisor < 1:
        raise ValueError("Positive integer divisor required")
    target = (2 * sum(weights.values()) + divisor) // (2 * divisor)
    result = {k: n // divisor for k, n in weights.items()}
    order = sorted(weights, key=lambda k: (-(weights[k] % divisor), k))
    for k in order[:target - sum(result.values())]:
        result[k] += 1
    return result


def request_rows(plan, rules):
    requests, audit = [], []
    credits, prereqs = 0, set()
    for i, (codes, hours) in enumerate(plan["entries"], 1):
        choices = [c for c in codes if c in rules and rules[c]["credits"] == hours]
        omitted = {c: "outside_course_panel" if c not in rules else "credit_mismatch"
                   for c in codes if c not in choices}
        audit.append({"row": i, "hours": hours, "selected": choices,
                      "unmodeled": omitted, "uncoded": not codes})
        if choices:
            credits += hours
            for c in choices:
                prereqs.update(rules[c]["prerequisites"])
            requests.append({"id": f"row-{i}", "courses": choices, "primary": choices[:1],
                             "count": 1, "mandatory": True})
    if len(requests) < 2:
        raise ValueError("A multi-course study requires at least two request groups")
    history = sorted(prereqs)
    return dict(majors=[plan["program"]], year=2, campus="UIUC",
                tags=["sim-cs-undergraduate", "sim-continuing"],
                requests=requests, completed=history, min_credits=credits, max_credits=credits), audit


def simulate(weights, programs, rules, scenario):
    demo = scenario["demo"]
    divisor = scenario["year_divisor"]
    counts = ({k: int(k in DEMO) for k in weights} if demo else apportion(weights, divisor))
    students, reports = [], []
    for index, label in enumerate(sorted(weights), 1):
        plan = programs[label]
        person, lines = request_rows(plan, rules)
        n = counts[label]
        reports.append({
            "program": label, "program_id": plan["program_id"], "url": plan["url"],
            "locator": plan["period"], "observed_program_registrations": weights[label],
            "simulated_records": n,
            "rounding_residual_in_enrollments": None if demo else n * divisor - weights[label],
            "sample_hours": plan["hours"], "included_hours": person["min_credits"],
            "unmodeled_hours": plan["hours"] - person["min_credits"], "rows": lines,
        })
        for i in range(1, n + 1):
            students.append({"id": f"sim-ui-{index:02d}-{i:04d}", **deepcopy(person)})
    return students, reports
