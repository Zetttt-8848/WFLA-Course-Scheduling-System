"""Independent cross-check of selected Fall 2026 JHU CS registration restrictions.

Source cards contain short, nonpersonal facts only. Run compare() against the
local public search projections. Non-contradiction never implies eligibility.
"""
from collections import Counter
import json

URL = "https://www.cs.jhu.edu/fall26/"
CHECKED = "2026-12-26"
# Keys are the department's rows, with canonical subject and section prefix.
# Caps in the first tuple are department values, then separate search values.
DESCRIPTORS = {
    "104": (19, (19,19,19,19), 1, "M 16:30 18:00|M 18:30 20:00|T 16:30 18:00|T 18:30 20:00"),
    "124": (19, (19,), 3, "MW 13:30 14:45"),
    "164": (28, (28,28), 3, "TR 16:30 17:45|TR 13:30 14:45"),
    "220": (29, (29,29,29,29), 4, "MWF 10:30 11:45|MWF 12:00 13:15|MWF 13:30 14:45|MWF 15:00 16:15"),
    "226": ((39,29), (43,32), 4, "MWF 12:00 13:15|MWF 13:30 14:45"),
    "229": (45, (45,45), 3, "MWF 09:00 09:50|MWF 10:00 10:50"),
    "230": (15, (15,15,15,15,15,15), 4,
            "R 16:30 17:20|F 10:00 10:50|F 11:00 11:50|F 12:00 12:50|F 13:30 14:20|F 15:00 15:50"),
}
CODES = tuple("EN.601."+s for s in DESCRIPTORS)
SEARCH = "https://courses.jhu.edu/?page=33&levels=Lower+Level+Undergraduate&terms=Fall+2026"
CS_CE = ("CS_major","CE_major","CS_minor","CE_minor")
PHASE_GROUPS = {"220":(*CS_CE,"EE_major","EE_minor"),
                "226":(*CS_CE,"CIS_minor","Robotics_minor"),"229":CS_CE,"230":CS_CE}
# A C+ qualifier is an affirmative fact about that course. No records of actual grades.
GATEWAYS = ("EN.500.112","EN.500.113","EN.500.114")
LATER = ("EN.500.132","EN.500.133","EN.500.134")
PREREQUISITES = {
    "220": ("AP_CS", *(c+">=C+" for c in (*GATEWAYS,"EN.580.200")), *LATER, "approved_equivalence"),
    "226": ("AP_CS","EN.601.220>=C+","EN.500.112>=C+","EN.500.132","approved_equivalence"),
    "229": ("EN.601.220",),
    "230": (*GATEWAYS,*LATER,"AP_CS","EN.601.220"),
}


def facts():
    rank = 969
    for suffix,(dept,caps,credits,times) in DESCRIPTORS.items():
        slots = times.split("|")
        if len(slots) != len(caps):
            raise ValueError("Check source coverage")
        for i,(clock,cap) in enumerate(zip(slots,caps)):
            sec = f"{i+1:02d}"
            intervals = [clock]
            if suffix == "230":
                intervals.insert(0,"TR 12:00 13:15")
            limit = dept[i] if isinstance(dept,tuple) else dept
            cs_only = suffix in {"104","124"} or (suffix,sec)==("164","01")
            struck = (suffix,sec)==("104","04")
            yield dict(course="EN.601."+suffix,section=sec,term="2026-fall",school_id="jhu.edu",
                       row_in_level=rank,source=URL,retrieved=CHECKED,search_source=SEARCH,
                       location="Homewood Campus", credits=credits, first="2026-08-31",
                       last="2026-10-26" if suffix=="104" else "2026-12-11",
                       department_limit=limit, search_limit=cap, discrepancy=limit!=cap, struck=struck,
                       matching_limit=cap if cap==limit and not struck else None,
                       intervals=[dict(zip(("days","start","end"),s.split())) for s in intervals],
                       audience=["CS_major"] if cs_only else list(PHASE_GROUPS.get(suffix,())),
                       no_expiry=suffix in {"104","124"},
                       open_annotation=(suffix,sec)==("164","02"),
                       incoming_first_year_only=suffix=="220" and sec in {"02","04"},
                       grades_posted=suffix in {"220","226"},
                       prior_any=list(PREREQUISITES.get(suffix,())),
                       exclusive_credit=["EN.601.231"] if suffix=="230" else [],
                       registration_verified=None,seat_available=None,confirmed_cancellation=None)
            rank += 1


def compare(rows):
    """Match the exact term, label, row and all intervals. Reject missing or extra rows."""
    index = {}
    for r in rows:
        if r["course"] in CODES:
            key = r["course"],r["section"]
            if key in index:
                raise ValueError("Repeated section")
            index[key] = r
    cards = list(facts())
    if set(index) != {(r["course"],r["section"]) for r in cards}:
        raise ValueError("Check course coverage")
    fields = ("term","school_id","location","row_in_level")
    for card in cards:
        r = index[card["course"],card["section"]]
        def shape(s):
            return (s["days"],s["start"],s["end"])
        if (any(r[k]!=card[k] for k in fields) or r["source"] != card["search_source"]
                or r["section_max"] != card["search_limit"] or r["credits"] != f'{card["credits"]}.00'
                or Counter(map(shape,r["intervals"])) != Counter(map(shape,card["intervals"]))
                or any(s[k]!=card[k] for s in r["intervals"] for k in ("first","last"))):
            raise ValueError("Review changed section facts")
    return summary()


def review(course, section, *, affiliations=None, qualifications=None, incoming_first_year=None,
           grades_posted=None, initial_restrictions=None, credits_claimed=()):
    """Conditional, anonymous exception flags only. No approval or capacity decision."""
    if any(isinstance(k,str) for k in (affiliations,qualifications,credits_claimed)) or any(
            a is not None and type(a) is not bool for a in (incoming_first_year,grades_posted,initial_restrictions)):
        raise ValueError("Supply sets of tokens and tri-state flags")
    card, = [r for r in facts() if (course,section)==(r["course"],r["section"])]
    warnings = []
    if card["struck"]:
        warnings.append("struck_in_department")
    if card["discrepancy"]:
        warnings.append("conflicting_denominators")
    if card["audience"] and (card["no_expiry"] or initial_restrictions is not False):
        if not card["no_expiry"] and initial_restrictions is None:
            warnings.append("check_restriction_window")
        if affiliations is None:
            warnings.append("check_affiliation")
        elif not set(affiliations).intersection(card["audience"]):
            warnings.append("outside_audience")
    if card["incoming_first_year_only"] and incoming_first_year is not True:
        warnings.append("check_incoming_status" if incoming_first_year is None else "not_incoming_first_year")
    if card["grades_posted"] and grades_posted is not True:
        warnings.append("check_grade_release" if grades_posted is None else "grades_pending")
    if card["prior_any"]:
        if qualifications is None:
            warnings.append("check_prerequisite")
        else:
            evidence = set(qualifications)
            evidence |= {token[:-4] for token in evidence if token.endswith(">=C+")}
            if not evidence.intersection(card["prior_any"]):
                warnings.append("missing_prerequisite_evidence")
    if set(credits_claimed).intersection(card["exclusive_credit"]):
        warnings.append("exclusive_credit")
    return dict(course=course,section=section,flags=warnings,source=URL,search_source=SEARCH,
                eligible=None,seat_available=None)


def summary():
    rows = list(facts())
    return dict(courses=len(CODES),sections=len(rows),clock_rows=sum(len(r["intervals"]) for r in rows),
                conflicting_limits=sum(r["discrepancy"] for r in rows),struck=sum(r["struck"] for r in rows),
                matching_not_struck=sum(r["matching_limit"] is not None for r in rows),
                incoming_only=sum(r["incoming_first_year_only"] for r in rows),
                no_expiry=sum(r["no_expiry"] for r in rows),actual_enrollment=None)


def progress_rows():
    yield dict(school_id="jhu.edu",term="2026-fall",scenario_id="jhu_cs_department_review",
               run_id="jhu-cs-v1-20261226",evidence_type="real_partial",status="reference_only",
               blocker="department_search_discrepancies_no_individual_eligibility_or_availability",
               artifact_path="university/policies/HOPKINS_CS.md",coverage=summary())


if __name__ == "__main__":
    print(json.dumps(list(progress_rows()),indent=2))
