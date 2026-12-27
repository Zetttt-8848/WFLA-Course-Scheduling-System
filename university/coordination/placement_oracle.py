"""Raw exhaustive checks for interchangeable academic placements."""
from __future__ import annotations

from fractions import Fraction
from itertools import product

from ..campus import fixtures as f
from ..campus.audit import audit
from ..campus.protocol import digest
from .oracle import require
from .placements import METHODS, execute


def example(access=True, available=True):
    d = f.system("physical-oracle", 3)
    d["patterns"]["same-day"] = [f.slot("M", "09:00", "10:00")]
    d["teachers"] = [f.staff("A", ["P"]), f.staff("B", ["P"]), f.staff("C", ["P"])]
    if not available:
        d["teachers"][1]["unavailable"] = [f.slot("M", "09:00", "10:00")]
    d["rooms"] = [f.building("H0", 3, features=["level"]), f.building("H1", 3, features=["level"]),
                  f.building("D0", 3, features=["level"] if access else []),
                  f.building("D1", 3, features=[])]
    groups = [dict(id="joint", sections=["LEC", "DIS"], requires_tags=["admitted"],
                   source="Explicit synthetic joint registration")]
    d["courses"] = [f.course("P", components=["LEC", "DIS"], registration_sets=groups)]
    lecture = [
        f.option("a", "M1", "H0", ["A", "C"], 2),
        f.option("b", "same-day", "H1", ["B", "C"], 3),
        f.option("c", "M1", "H1", "A", 2),
        f.option("d", "M2", "H0", "B", 3)]
    discussion = [
        f.option("e", "M2", "D0", "A", 3), f.option("f", "M2", "D1", "C", 3),
        f.option("g", "M2", "D1", "B", 2), f.option("h", "M1", "H0", "A", 3)]
    d["sections"] = [f.section("LEC", "P", lecture, reserves={"priority": 1}),
                     f.section("DIS", "P", discussion, component="DIS")]
    d["students"] = [f.person(f"U{i}", ["P"], features=["level"] if i == 0 else [],
                              majors=[f"G{i % 2}"],
                              tags=["admitted"] + (["priority"] if i == 1 else []))
                     for i in range(3)]
    return d


def exhaustive():
    reports = []
    for access, available in product((False, True), repeat=2):
        doc = example(access, available)
        choices = [[None, *(o["id"] for o in section["options"])] for section in doc["sections"]]
        valid, possible = [], set()
        attempts = 0
        for placements, seats in product(product(*choices), product((0, 1), repeat=3)):
            attempts += 1
            allocated = {"R1": [dict(course="P", sections=["LEC", "DIS"])]}
            enrollment = {p["id"]: allocated if flag else {}
                          for p, flag in zip(doc["students"], seats, strict=True)}
            opened = {s["id"]: opt for s, opt in zip(doc["sections"], placements, strict=True) if opt}
            cand = dict(input_hash=digest(doc), assignments=enrollment, open=opened)
            checked = audit(doc, cand)
            if checked["valid"]:
                possible.update(u for u, row in checked["outcomes"].items() if row["complete"])
                valid.append(checked)
        require(valid, "No feasible miniatures")

        def score(review):
            ratios = [Fraction(g["K"], g["N"]) for g in review["groups"]]
            return -review["K"], -min(ratios)

        optimum = min(map(score, valid))
        for method in METHODS:
            solution = execute(doc, method=method)
            require(solution["solver"]["complete_search"] and solution["audit"]["valid"] and
                    score(solution["audit"]) == optimum, "Physical grouping changed optimal service")
        reports.append(dict(access=access, available=available, attempted=attempts,
                            valid=len(valid), possible=len(possible), K=-optimum[0],
                            worst=[-optimum[1].numerator, optimum[1].denominator]))
    return reports
