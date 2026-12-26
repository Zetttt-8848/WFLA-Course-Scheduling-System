"""Berkeley CSIR examples from Fall 2017. Teaching activity has two separate ledgers."""

from __future__ import annotations

from collections import defaultdict
from fractions import Fraction
import re

from ..common import check, digest, get, source_record
from .audit import cli, progress, read

FILE = "berkeley_credit.json"
URL = "https://opa.berkeley.edu/node/333"
LEVEL = "https://academic-senate.berkeley.edu/course-toolbox/6.4.1"
TERM = "Fall 2017"
# The pay-unit relationships and reference totals below were coded from these paragraphs.
TEXT_SHA = "0d14302ce098f89253632fd6b273ae4bc2a8b840addda5a6e83253ba7569cc8c"
MCB = "Molecular & Cell Biology"
PMB = "Plant and Microbial Biology"
AA = "African-American Studies"
LA = "Landscape Architecture & Environmental Planning"
IB = "Integrative Biology"
EPS = "Earth & Planetary Science"
ESPM = "Environmental Science, Policy, & Management"
CRP = "City & Regional Planning"
# Each dict represents one teaching role on this bundle, never a cross-course person identifier.
# An empty dict means no academic pay department. A null value is an unreported split.
# A null list means there is no published pay status at all.
ROLES = [
    [{IB: 100}],
    [{"Rhetoric": 100}],
    [{AA: None, "Undergraduate Interdisciplinary Studies": None}],
    [{EPS: 50, ESPM: 50}],
    [{}],
    [{MCB: 100}, {PMB: 100}, {PMB: 100}],
    [{LA: 100}],
    [{}, {"Chemistry": None, MCB: None}],
    None, None, None,
]
N = [1, 1, 1, 1, 1, 3, 1, 2, 1, 2, 1]
# Reference by credited unit in the first eight cases. BIOLOGY 1A uses exact thirds
# underlying the displayed 0.33 and 0.67 class credits.
CHECKS = [
    {IB: ["1", "232", "464"]},
    {"Rhetoric": ["1", "13", "26"]},
    {AA: ["1", "185", "555"]},
    {EPS: ["1/2", "1", "1"], ESPM: ["1/2", "1", "1"]},
    {MCB: ["1", "2", "5"]},
    {MCB: ["1/3", "152", "456"], PMB: ["2/3", "304", "912"]},
    {LA: ["1", "52", "156"]},
    {"Chemistry": ["1/2", "25", "100"], MCB: ["1/2", "176", "704"]},
    None, None, None,
]
METRICS = ["classes", "enrollments", "student_credit_hours"]
NUMBERS = {"ug": [1, 199], "graduate_sample_range": [200, 299]}
SOURCE_PARAS = [32, 36, 40, 44, 48, 52, 58, 65, 74, 78, 83]


def _weights(listed, pay):
    check(isinstance(pay, dict) and all(type(k) is str and k.strip() for k in pay), "Academic pay status")
    if not pay:
        return {listed: Fraction(1)}
    unknown = all(x is None for x in pay.values())
    check(unknown or (all(type(x) is int and x > 0 for x in pay.values())
                      and sum(pay.values()) == 100), "Payment distribution percentages")
    if listed in pay:
        return {listed: Fraction(1)}
    if len(pay) == 1:
        return {next(iter(pay)): Fraction(1)}
    check(not unknown, "Missing nonmatching payroll proportions")
    return {k: Fraction(x, 100) for k, x in pay.items()}


def _ledger(entries):
    totals = defaultdict(lambda: [Fraction(0) for _ in METRICS])
    for unit, values in entries:
        for i, x in enumerate(values):
            totals[unit][i] += x
    return {unit: [str(x) for x in row] for unit, row in totals.items()}


def allocate(listings, pay_roles, *, contact_minutes=None):
    """One class or a documented equal-half two-code bundle. Never infer a pay unit from a name."""
    check(type(listings) is list and len(listings) in (1, 2), "One or two listings")
    seen = set()
    by_listing = []
    for x in listings:
        unit = x["unit"]
        check(all(type(s) is str and s.strip() for s in (unit, x["number"])), "Course key")
        check((unit, x["number"]) not in seen, "Repeated listing")
        seen.add((unit, x["number"]))
        check(all(type(v) is int and v >= 0 for v in (x["enrollments"], x["sch"])), "Invalid activity")
        by_listing.append((unit, [1, x["enrollments"], x["sch"]]))
    result = {"listing_units": _ledger(by_listing), "credited_units": None, "flows": None}
    if pay_roles is None:
        check(contact_minutes is None, "Cannot assign contact minutes without pay data")
        return result
    check(type(pay_roles) is list and pay_roles, "Teaching roles")
    contacts = [1] * len(pay_roles) if contact_minutes is None else contact_minutes
    check(type(contacts) is list and len(contacts) == len(pay_roles)
          and all(type(c) is int and c > 0 for c in contacts), "Positive contact minutes per role")
    flows = []
    for unit, (_, enrolled, sch) in by_listing:
        for pay, contact in zip(pay_roles, contacts):
            for dest, pct in _weights(unit, pay).items():
                share = pct * Fraction(contact, sum(contacts))
                flows.append(((unit, dest), [share / len(listings), share * enrolled, share * sch]))
    result["credited_units"] = _ledger((dest, w) for (_, dest), w in flows)
    result["flows"] = [{"listing": a, "credit": b, "values": v} for (a, b), v in _ledger(flows).items()]
    return result


def _case(i, listings):
    return {"source_paragraph": SOURCE_PARAS[i], "listings": listings,
            "teaching_roles": N[i], "pay_roles_pct": ROLES[i]}


def _listing(unit, section, en, sch):
    unit = unit.replace("Molecular and Cell Biology", MCB)
    value = int(re.search(r"\d+", section)[0])
    check(1 <= value <= 299, "Unexpected class level")
    return {"unit": unit, "number": section, "level": "ug" if value < 200 else "graduate",
            "enrollments": int(en), "sch": int(sch.replace(",", ""))}


def parse(raw):
    from bs4 import BeautifulSoup
    paragraphs = [" ".join(x.get_text(" ").split()) for x in BeautifulSoup(raw, "html.parser").select("p")]
    check(digest(paragraphs[11:86]) == TEXT_SHA, "CSIR rule or historical evidence changed; review coding")
    check(all("Fall 2017" in paragraphs[n] for n in (30, 72)), "Year")
    result = []
    for i, n in enumerate(SOURCE_PARAS[:-1]):
        pattern = (r"([A-Za-z ,&-]+) (C?\d+[A-Z]*-\d+) had (\d+) enrollments(?: and|,)"
                   r" generated ([\d,]+) (?:SCH|student credit hours)")
        hits = re.findall(pattern, paragraphs[n])
        check(len(hits) == (2 if n in (58, 65) else 1), n)
        result.append(_case(i, [_listing(unit.strip(), sec, en, sch) for unit, sec, en, sch in hits]))
    p = paragraphs[82]
    units = re.fullmatch(r"(City and Regional Planning) (C139-001) and (Political Science) (C139-001) were crosslisted\.", p)
    counts = re.findall(r"(\d+) students enrolled under the (.+?) code, generating (\d+) SCH", paragraphs[83])
    check(units and [unit for _, unit, _ in counts] == [CRP, "Political Science"], "C139 aliases")
    result.append(_case(10, [_listing(unit, units[2 * (i+1)], en, sch)
                             for i, (en, unit, sch) in enumerate(counts)]))
    return result

def collect():
    from bs4 import BeautifulSoup
    raw, levels = get(URL), get(LEVEL)
    courses = " ".join(BeautifulSoup(levels, "html.parser").get_text(" ").split())
    check("Courses numbered 1-199 are undergraduate level" in courses and
          "Courses numbered 200+ are graduate level" in courses, "Course numbering")
    facts = parse(raw)
    return {"school_id": "berkeley.edu", "term": TERM, "course_ranges_used": NUMBERS,
            "evidence_text_digest": TEXT_SHA, "metrics": METRICS, "facts": facts,
            "sources": {"csir": source_record(URL, raw, facts), "numbering": source_record(LEVEL, levels, NUMBERS)},
            "ledgers": [allocate(x["listings"], x["pay_roles_pct"]) for x in facts]}


def _sum(ledger):
    return [sum(Fraction(v) for v in col) for col in zip(*ledger.values())]


def validate(d):
    check((d["school_id"], d["term"], d["course_ranges_used"], d["metrics"], d["evidence_text_digest"]) ==
          ("berkeley.edu", TERM, NUMBERS, METRICS, TEXT_SHA), "Scope")
    check(digest(d["facts"]) == "15d80fa80f8f83d7e8304c0d1340a452689070d2a5499831050e2d06862a21f6",
          "Historical cases")
    for name, url, obj in (("numbering", LEVEL, NUMBERS), ("csir", URL, d["facts"])):
        s = d["sources"][name]
        check((s["url"], s["selected_sha256"]) == (url, digest(obj)), name)
    check(len(d["facts"]) == len(d["ledgers"]) == len(CHECKS), "Missing cases")
    stats = defaultdict(int)
    for i, (x, y) in enumerate(zip(d["facts"], d["ledgers"])):
        listings = x["listings"]
        check(_case(i, listings) == x and y == allocate(listings, ROLES[i]), "Ledger replay")
        check(CHECKS[i] == y["credited_units"], "Published case allocation mismatch")
        en, sch = (sum(z[k] for z in listings) for k in ("enrollments", "sch"))
        check(_sum(y["listing_units"]) == [len(listings), en, sch], "Listing totals")
        if ROLES[i] is not None:
            check(len(ROLES[i]) == N[i] and _sum(y["credited_units"]) == [1, en, sch], "Credit totals")
        if any(z["level"] != "ug" for z in listings):
            check(i == 3 and en == sch == 2, "Graduate case kept apart")
            continue
        for k, value in (("ug_course_bundles", 1), ("ug_course_listings", len(listings)),
                         ("ug_course_enrollments", en), ("ug_course_sch", sch),
                         ("ug_course_teaching_roles", N[i]), ("ug_course_crosslists", int(len(listings) > 1))):
            stats[k] += value
        if ROLES[i] is None:
            stats["ug_bundles_pay_unknown"] += 1
            stats["ug_enrollments_pay_unknown"] += en
            stats["ug_sch_pay_unknown"] += sch
        else:
            for flow in y["flows"]:
                if flow["listing"] != flow["credit"]:
                    stats["ug_enrollments_other_department_credit"] += Fraction(flow["values"][1])
                    stats["ug_sch_other_department_credit"] += Fraction(flow["values"][2])
    check(all(int(x) == x for x in stats.values()), "Nonintegral sample totals")
    return [{"term": TERM, "example_bundles": len(d["facts"]), "graduate_course_bundles_separate": 1,
             **{k: int(v) for k, v in stats.items()}, "students_by_home_unit": None, "unique_staff": None}]


def examples(*, include_graduate=False):
    d = read(FILE)
    validate(d)
    return [{**x, **y} for x, y in zip(d["facts"], d["ledgers"])
            if include_graduate or all(z["level"] == "ug" for z in x["listings"])]


def progress_rows():
    d = read(FILE)
    yield from progress(d, validate(d), "berkeley_historical_csir_credit_allocation", FILE,
                        "selected_examples_course_level_not_student_home_unit_or_faculty_availability")


if __name__ == "__main__":
    cli(FILE, validate, collect)
