"""JHU Fall 2026 co-registration: human-reviewed semantics of matching catalog fields.

No student data. Missing, non-applicable and unresolved values stay distinct.
No benefit is assumed from prior credit unless expressly specified.
"""
from collections import Counter, defaultdict
from itertools import product, combinations
from pathlib import Path
import json

CHECKED = "2026-12-26"
BASE = "https://e-catalogue.jhu.edu/course-descriptions/"
DEFINITIONS = ("https://studentaffairs.jhu.edu/registrar/wp-content/uploads/sites/23/"
               "2023/08/Requisite-Definitions.pdf#page=1")
AUDIT = Path(__file__).with_name("hopkins-coreqs.json")
SLUGS = {
    "AS.020":"biology","AS.030":"chemistry","AS.271":"earth___planetary_sciences",
    "AS.374":"military_science","EN.510":"materials_science___engineering",
    "EN.520":"electrical___computer_engineering","EN.530":"mechanical_engineering",
    "EN.540":"chemical___biomolecular_engineering","EN.553":"applied_mathematics___statistics",
    "EN.580":"biomedical_engineering",
}
# All outer groups, at least one course in each inner group.
_MUST = {
    "AS.271.497":(("AS.271.496",),),
    "AS.374.110":(("AS.374.101","AS.374.102"),),
    "AS.374.210":(("AS.374.201",),),
    "AS.374.310":(("AS.374.301",),),
    "AS.374.410":(("AS.374.401","AS.374.402"),),
    "EN.510.311":(("AS.171.102",),),
    "EN.510.428":(("EN.510.315",),("EN.510.313",)),
    "EN.520.230":(("EN.520.231",),),
    "EN.520.231":(("EN.520.230",),),
    "EN.530.111":(("EN.530.115",),),
    "EN.530.231":(("EN.530.232",),),
    "EN.530.232":(("EN.530.231",),),
    "EN.530.329":(("EN.530.327",),),
    "EN.580.231":(("EN.580.233",),),
    "EN.580.233":(("EN.580.231",),),
}
_RECITALS = ("310.701","340.701","350.701","380.701","410.701","415.701","420.701",
             "425.309","425.701","430.701","450.701","460.701","470.309","470.701","530.701")
for _label in _RECITALS:
    _MUST["PY."+_label] = (("PY.100.100","PY.100.101","PY.050.100","PY.050.101"),)

# One of the department's "Corequisite(s)" fields can explicitly forbid simultaneous enrollment.
_STAT = ("EN.553.471","EN.553.472","EN.553.671","EN.553.672")
_EXCLUDE = {
    "AS.030.225":("AS.030.227",),"AS.030.227":("AS.030.225",),
    "EN.540.311":("EN.540.313",),"EN.540.313":("EN.540.311",),
    "EN.553.171":_STAT,"EN.553.471":("EN.553.171",),
}
_WAIT = {"AS.020.316"}
# Selected prerequisite distinctions only. Non-members may have additional requirements.
_EE = (("AS.110.107","AS.110.109"),("AS.171.102","AS.171.108","AS.171.106"),("AS.173.112","AS.173.116"))
_LAB_TRAINING = {"AS.020.316","AS.030.225","EN.510.428","EN.520.230","EN.520.231",
                 "EN.530.232","EN.530.329","EN.540.311","EN.540.313","EN.580.231"}
CASES = ("EN.510.311","EN.510.428","EN.520.230","EN.530.111","EN.530.231","EN.530.329","EN.580.231")
_COUNTS = {"EN.510.311":(1,5),"EN.510.428":(2,1,1),"EN.520.230":(1,4),
           "EN.530.111":(1,5),"EN.530.231":(1,1),"EN.530.329":(1,1),"EN.580.231":(1,4)}


def annotations():
    cards = {}
    for code in sorted(set(_MUST)|set(_EXCLUDE)|_WAIT):
        kind = "require" if code in _MUST else "exclude" if code in _EXCLUDE else "review"
        page = ("https://e-catalogue.jhu.edu/peabody/" if code=="PY.425.309" else
                BASE+"recitals/" if code.startswith("PY.") else BASE+SLUGS[code[:6]]+"/")
        cards[code] = dict(
            school_id="jhu.edu",course=code,term="2026-fall",edition="2026-27",source=page,
            checked=CHECKED,field="Corequisite(s)" if code not in _WAIT else "Prerequisite(s)",
            definition=DEFINITIONS,kind=kind,required_all_of_any=_MUST.get(code,()),
            barred_concurrent=_EXCLUDE.get(code,()),section_choices_verified=None,
            prior_or_concurrent_option="AS.020.306" if code=="AS.020.316" else None,
            alternative_prior_pair_to_review=("EN.540.202","EN.540.307") if code=="AS.020.316" else None,
            selected_prerequisites=_EE if code.startswith("EN.520.") else None,
            lab_training_before_registration=True if code in _LAB_TRAINING else None,
            selected_barred_after=_STAT if code=="EN.553.171" else (),
            credit_exclusion_prior=("EN.580.221",) if code.startswith("EN.580.") else (),
            extra_tba_labs=4 if code=="EN.530.232" else None,registration_verified=None)
    return cards


def review(courses):
    """Evaluate this specific term's codes, keeping uncovered rows separate. No eligibility verdict."""
    if isinstance(courses,str):
        raise ValueError("Pass the course-code collection")
    cards,selected = annotations(),set(courses)
    missing,forbidden,unclear = [],set(),[]
    for code in sorted(selected):
        item = cards.get(code)
        if not item or item["kind"]=="review":
            unclear.append(code)
            continue
        for group in item["required_all_of_any"]:
            if selected.isdisjoint(group):
                missing.append((code,group))
        for other in selected.intersection(item["barred_concurrent"]):
            forbidden.add(tuple(sorted((code,other))))
    return dict(missing=missing,forbidden=sorted(forbidden),unresolved_or_outside=unclear,
                registration_verified=None)


def _timing(rows):
    """Check intersections of candidate dates with half-open wall-clock intervals."""
    uncertain = False
    meetings = []
    for r in rows:
        uncertain |= bool(r["review_fields"]) or not r["intervals"]
        for event in r["intervals"]:
            if not all(event.get(k) for k in ("start","end","calendar_dates")):
                uncertain = True
            else:
                meetings.append(event)
    for a,b in combinations(meetings,2):
        if max(a["start"],b["start"])<min(a["end"],b["end"]) and (
                not set(a["calendar_dates"]).isdisjoint(b["calendar_dates"])):
            return "overlap"
    return "unresolved" if uncertain else "time_compatible"


def bundles(rows, root):
    """Enumerate observed alternatives for one of seven reviewed single-target cases."""
    if root not in CASES:
        raise ValueError("No reviewed case")
    wanted = (root,)+tuple(group[0] for group in _MUST[root])
    by_course = {code:{} for code in wanted}
    for r in rows:
        c,sec = r["course"],r["section"]
        if c not in by_course:
            continue
        if r["term"]!="2026-fall" or r["school_id"]!="jhu.edu" or sec in by_course[c]:
            raise ValueError("Duplicate key or scope mismatch")
        by_course[c][sec] = r
    for choice in product(*(d.values() for d in by_course.values())):
        yield dict(root=root,keys=tuple((r["course"],r["section"]) for r in choice),
                   limits=tuple(r["section_max"] for r in choice),status=_timing(choice),
                   credits=tuple(r["credits"] for r in choice),sources=tuple(r["source"] for r in choice),
                   calendar_scope="projected",registration_verified=None)


def bounds(rows, root):
    """Necessary section-count bound only. Any unresolved bundle prevents a definitive comparison."""
    rows = list(rows)
    options = list(bundles(rows,root))
    for code,n in zip((root,)+tuple(g[0] for g in _MUST[root]),_COUNTS[root]):
        seen = {r["section"] for r in rows if r["course"]==code}
        if seen!={f"{i:02d}" for i in range(1,n+1)}:
            raise ValueError("Section universe changed")
    counts = Counter(o["status"] for o in options)
    # Count each reachable section at most once, even when many alternatives share it.
    participating = defaultdict(dict)
    for choice in options:
        for (c,s),limit in zip(choice["keys"],choice["limits"]):
            if choice["status"]=="time_compatible":
                participating[c][s] = limit
    ready = bool(options) and not counts["unresolved"] and all(
        type(v) is int and v>0 for choice in options for v in choice["limits"])
    totals,upper,base,deficit = None,None,None,None
    if ready:
        totals = {c:sum(participating[c].values()) for c,_ in options[0]["keys"]}
        upper = min(totals.values())
        base = sum(r["section_max"] for r in rows if r["course"]==root)
        deficit = max(0,(95*base+99)//100-upper)
    return dict(root=root,options=len(options),status=dict(counts),reachable_nominal_by_course=totals,
                simultaneous_packages_at_most=upper,if_fully_requested_root=base,
                additional_complete_packages_needed_at_least_for_95=deficit,
                real_demand=None,confirmed_available=None)


def audit(rows):
    rows = list(rows)
    if any(r["term"]!="2026-fall" or r["school_id"]!="jhu.edu" for r in rows):
        raise ValueError("Scope mismatch")
    if len({(r["course"],r["section"]) for r in rows})!=len(rows):
        raise ValueError("Duplicate key")
    if len(rows)!=2529:
        raise ValueError("Use the full P43 projection including canceled keys")
    cards = annotations()
    marked = [r for r in rows if "corequisites" in r["flags"]]
    if len(marked)!=69 or set(cards)!={r["course"] for r in marked}:
        raise ValueError("Recheck flagged courses")
    return dict(term="2026-fall",edition="2026-27",checked=CHECKED,observations=len(rows),
                flagged_keys=len(marked),flagged_courses=len(cards),
                course_semantics=dict(Counter(c["kind"] for c in cards.values())),
                key_semantics=dict(Counter(cards[r["course"]]["kind"] for r in marked)),
                source_fields=["Corequisite(s)","Prerequisite(s)","course","section","section_max","intervals"],
                source_pages=sorted({r["source"] for r in marked}),
                cases=[bounds(rows,c) for c in CASES])


def summary():
    return json.loads(AUDIT.read_text("utf8"))


def progress_rows():
    yield dict(school_id="jhu.edu",term="2026-fall",scenario_id="corequisites_catalog_reconciliation",
               run_id="jhu-coreqs-v1-20261226",evidence_type="real_partial",status="reference_only",
               blocker="candidate_times_only_unknown_real_demand_prior_credit_and_eligibility",
               artifact_path="university/policies/HOPKINS_COREQS.md",coverage=summary())


if __name__=="__main__":
    print(json.dumps(summary(),indent=2))
