"""Spring 2027 public pilot listing. Keep cohorts, duplicate keys and dates separate."""
from __future__ import annotations

from collections import Counter
import re

from .review import HERE, digest, official, read, require

PILOT = "d4668445476662d807efe02b6c976a11f499cf6d193a85c57f058db4e1e79146"


def pilot_data():
    data = read(HERE / "pilot.json")
    require(digest(data) == PILOT, "Review spring pilot")
    require(all(official("nd.edu", data[k]) for k in ("source", "about")), "Check pilot host")
    return data


def listed(text):
    """Extract only paired section and CRN strings, discarding intervening instructor labels."""
    raw = " ".join(text.split())
    result = re.findall(r"MOR 40101-(\d{2})\b(?:(?!MOR 40101-).)*?\bCRN:\s*(\d{5})\b", raw)
    require(len(result) == len(re.findall(r"MOR 40101-", raw))
            == len(re.findall(r"\bCRN:", raw)), "Missing pilot identifier")
    return result


def report_pilot(p):
    numbers = Counter(r[0] for r in p["rows"])
    crns = Counter(r[1] for r in p["rows"])
    rows = []
    for position, (section, crn, key) in enumerate(p["rows"], 1):
        rule = p["rulebook"][key]
        rows.append(dict(position=position, section=section, crn=crn, rule=key,
                         group=rule["group"], restriction=rule["one_of"] != [[]],
                         intended=rule.get("intended"), repeated_section=numbers[section] > 1,
                         repeated_crn=crns[crn] > 1, available_seats=None, meets=None))
    return dict(term=p["term"], course=p["course"], credits=p["credits"],
                participation=p["participation"], sections_announced=p["sections_announced"],
                displayed=len(rows), grouped_rows=dict(Counter(r["group"] for r in rows)),
                unique_sections=len(numbers), unique_crns=len(crns),
                disputed_positions=[r["position"] for r in rows if r["repeated_crn"] or r["repeated_section"]],
                restricted=sum(r["restriction"] for r in rows), rows=rows, digest=PILOT,
                N=None, K=None, hard_violations=None, pass_95=None)


def cohort_condition(p, rule, facts):
    """Three-valued screen for a single printed cohort clause. No registration authority.

    Each path is a conjunction of facts. At least one complete path is needed. Unknowns
    cannot establish a restriction, a waiver, an approval or entitlement to enrollment.
    """
    require(type(rule) is str and rule in p["rulebook"], "Unrecognized cohort")
    paths = p["rulebook"][rule]["one_of"]
    allowed = {condition for group in p["rulebook"].values()
               for path in group["one_of"] for condition in path}
    require(type(facts) is dict and set(facts) <= allowed
            and all(v is None or type(v) is bool for v in facts.values()),
            "Supply only confirmed, negated or unknown cohort predicates")
    possible = [path for path in paths if not any(facts.get(k) is False for k in path)]
    if any(all(facts.get(k) is True for k in path) for path in possible):
        return "condition_met"
    if possible:
        return "review"
    return "outside_cohort"
