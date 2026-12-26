"""Krieger School, first-year writing and seminar rules. Fall 2026 only."""
from collections import Counter
from datetime import date
import json
from pathlib import Path
import re

CHECKED = "2026-12-26"
KSAS = ("https://e-catalogue.jhu.edu/ksas-wse/undergraduate-policies/academic-policies/"
        "requirements-bachelors-degree/")
WRITING = "https://e-catalogue.jhu.edu/course-descriptions/as-university-writing-program/"
GUIDE = "https://krieger.jhu.edu/academics/first-year-foundation/"
AUDIT = Path(__file__).with_name("hopkins-foundation.json")
CODE = "AS.004.101"
FIRST = "first_year"
UPPER = "rising_sophomore_through_senior_or_incoming_transfer"
# Reviewed Special Notes, each keyed by the section number, not a numerical cutoff.
_GROUPS = {
    UPPER:("01","02","03","04","05","06","07","08","10"),
    FIRST:("09","11","12","13","14","15","16","17","18","19","20","21","22",
           "23","24","25","26","27","28","29","30","31","32","33","34","35","36"),
}


def annotations():
    """Reserved audience and nominal section maximum. Exact grants and live seats unknown."""
    groups = {}
    for group,sections in _GROUPS.items():
        for sec in sections:
            pos = 87+int(sec)
            page = (pos-1)//30+1
            url = f"https://courses.jhu.edu/?page={page}&levels=Lower+Level+Undergraduate&terms=Fall+2026"
            if (CODE,sec) in groups:
                raise ValueError("Section in multiple reserved-audience groups")
            groups[CODE,sec] = dict(
                school_id="jhu.edu",term="2026-fall",course=CODE,section=sec,source=url,
                locator="Special Notes / Enrollment Limit",checked=CHECKED,catalogue=WRITING,
                row_in_level=pos,nominal_limit=12,audience=group,release_date=None,
                individual_eligibility=None,verified_seats=None,subquota=None)
    return groups


def _slots(row):
    if (row["term"]!="2026-fall" or row["school_id"]!="jhu.edu"
            or row["location"]!="Homewood Campus" or row["review_fields"] or not row["intervals"]):
        raise ValueError("Check time scope and review flags")
    slots = []
    for t in row["intervals"]:
        if not t["calendar_dates"] or not t["start"] or not t["end"] or t["start"]>=t["end"]:
            raise ValueError("Missing or invalid projected time")
        slots.append((t["start"],t["end"],frozenset(date.fromisoformat(d) for d in t["calendar_dates"])))
    return slots


def offerings(rows):
    refs = annotations()
    seen,seminars = set(),set()
    for r in rows:
        code = r["course"]
        key = code,r["section"]
        writing = code==CODE
        if not writing and not re.fullmatch(r"AS\.001\.\d{3}",code):
            continue
        if key in seen or r["credits"]!="3.00" or r["school"]!="Krieger School of Arts and Sciences":
            raise ValueError("Unexpected registration metadata")
        seen.add(key)
        if writing:
            ref = refs.get(key)
            if (not ref or r["row_in_level"]!=ref["row_in_level"] or r["source"]!=ref["source"] or
                    r["section_max"]!=ref["nominal_limit"] or "reserved" not in r["flags"]):
                raise ValueError("Confirm reserved section")
        else:
            seminars.add(code)
        _slots(r)
        yield dict(key=key,group=ref["audience"] if writing else "seminar",
                   section_max=r["section_max"],source=r["source"],row_in_level=r["row_in_level"],
                   requirement_source=KSAS,checked=CHECKED,individual_eligibility=None,
                   term="2026-fall",school_id="jhu.edu",intervals=r["intervals"])
    if len(seen)!=123 or len(seminars)!=87 or not refs.keys()<=seen:
        raise ValueError("Check coverage")


def _overlap(a,b):
    return any(max(s,u)<min(e,v) and not dates.isdisjoint(other)
               for s,e,dates in a for u,v,other in b)


def possible_pairs(rows):
    """Optional two-course fall scenario only. No claim all first-years owe writing this term."""
    raw = list(rows)
    cards = list(offerings(raw))
    labels = {r["key"]:r["group"] for r in cards}
    times = {(r["course"],r["section"]):_slots(r) for r in raw if (r["course"],r["section"]) in labels}
    for key,group in labels.items():
        if group!="seminar":
            continue
        for item,other in labels.items():
            if other==FIRST:
                yield dict(seminar=key,writing=item,overlap=_overlap(times[key],times[item]),
                           registration_verified=None)


def audit(rows):
    rows = list(rows)
    cards = list(offerings(rows))
    pairs = list(possible_pairs(rows))
    return dict(checked=CHECKED,term="2026-fall",source=KSAS,course_rule=WRITING,
                query_pages=sorted({r["source"] for r in cards}),section_keys=len(cards),
                counts=dict(Counter(r["group"] for r in cards)),
                nominal={g:sum(r["section_max"] for r in cards if r["group"]==g)
                         for g in ("seminar",FIRST,UPPER)},
                optional_fall_pairs=len(pairs),pairs_with_time_overlap=sum(p["overlap"] for p in pairs),
                writing_keys_in_nonoverlap_pairs=len({p["writing"] for p in pairs if not p["overlap"]}),
                seminar_keys_in_nonoverlap_pairs=len({p["seminar"] for p in pairs if not p["overlap"]}),
                available_seats=None,simultaneous_requirement_for_all_first_years=None,
                enrollment=None,school_split=None)


def summary():
    return json.loads(AUDIT.read_text("utf8"))


def progress_rows():
    yield dict(school_id="jhu.edu",term="2026-fall",scenario_id="ksas_foundation_groups",
               run_id="jhu-fyf-v1-20261226",evidence_type="real_partial",status="reference_only",
               blocker="known_section_audiences_unknown_quotas_and_semester_choices",
               artifact_path="university/policies/HOPKINS_FOUNDATION.md",coverage=summary())


if __name__=="__main__":
    print(json.dumps(summary(),indent=2))
