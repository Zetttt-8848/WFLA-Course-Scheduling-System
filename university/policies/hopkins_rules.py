"""Conditional KSAS scheduling diagnostics. No inferred department denominator."""
import argparse
from collections import Counter, defaultdict
from datetime import date
from functools import lru_cache
import json
from pathlib import Path

from . import _clock, _days, load_profiles

HANDBOOK = ("https://sites.krieger.jhu.edu/faculty-affairs/files/2026/04/"
            "KSAS-Chairs-Handbook-March-2026_REM.pdf")
FALL = "https://studentaffairs.jhu.edu/registrar/faculty-staff/classroom-reservation-2/"
DATA = Path(__file__).with_name("hopkins-rule-audit.json")


def _tri(*args):
    if any(x is not None and type(x) is not bool for x in args):
        raise ValueError("Expected True, False or unknown (None)")


def _minutes(clock):
    return int(clock[:2])*60 + int(clock[3:])


@lru_cache(maxsize=1)
def _named_slots():
    return frozenset((r["days"],r["start"],r["end"]) for r in load_profiles()["jhu.edu"]["templates"])


def slot(days,start,end,component=None):
    """One recurring clock. Preserve boundary and exception questions for the registrar."""
    _days(days)
    _clock(start,end)
    duration = _minutes(end)-_minutes(start)
    prime_start = "10:00"<=start<"14:30"
    prime_overlap = start<"14:30" and end>"10:00"
    prime_inside = "10:00"<=start and end<="14:30"
    start_after_six = start>"18:00"
    if start_after_six:
        label = "evening_reference"
    elif len(days)==1 and component in ("Lab","Laboratory","Discussion Section"):
        if ("08:00"<=start and end<="09:00") or start>"13:30":
            label = "weekly_section_window"
        else:
            label = "review_section_exception"
    elif len(days)==1 and component=="Seminar" and duration==150:
        label = "weekly_seminar_window" if start>"13:30" else "review_seminar_window"
    elif (days,start,end) in _named_slots():
        label = "template_match"
    elif start=="18:00":
        label = "evening_boundary"
    else:
        label = "review_other_pattern"
    return dict(pattern=label, prime_by_start=prime_start, prime_any_overlap=prime_overlap,
                prime_full_containment=prime_inside, prime_consensus=prime_inside if prime_inside==prime_overlap else None,
                inside_general_pool_hours=start>="08:00" and end<="23:00",
                block_source=HANDBOOK+"#page=54", hours_source=FALL, policy_approved=None)


def nested_morning(weekly):
    """Supply all days for a single four/five-meeting course, as distinct day-level clocks."""
    if len(weekly) not in (4,5) or len({d for d,_,_ in weekly})!=len(weekly):
        raise ValueError("Check number of distinct meeting days")
    checks = {}
    for day,start,end in weekly:
        if day not in tuple("MTWRF"):
            raise ValueError("Use a single weekday")
        _clock(start,end)
        if day in ("T","R") and start<"12:00":
            checks[day] = (start=="09:00" and end<="10:15") or (start=="10:30" and end<="11:45")
    return dict(nesting_checks=checks,source=HANDBOOK+"#page=54",other_rules_verified=None)


def prime_membership(*, level, department_space, advising_coordinated_large, after_six):
    """General-time policy exemptions and the prime-share denominator differ."""
    _tri(department_space,advising_coordinated_large,after_six)
    if level not in ("undergraduate","graduate",None):
        raise ValueError("Use an explicit level")
    if after_six or advising_coordinated_large or (level=="graduate" and department_space):
        return False
    if after_six is None or advising_coordinated_large is None:
        return None
    if level=="undergraduate" or department_space is False:
        return True
    return None


def department_bounds(units, *, scope_complete):
    """Exact extremes for independent tri-state flags. Input is one department and one term.

    A unit ID must represent a registrar-defined course counting unit, not a
    meeting. One cannot replace this list by a filtered extract of UG slots.
    """
    if type(scope_complete) is not bool:
        raise ValueError("Confirm completeness or leave scope incomplete")
    seen, mandatory = set(), []
    optional = []
    for uid,included,prime in units:
        _tri(included,prime)
        if not isinstance(uid,str) or not uid.strip() or uid in seen:
            raise ValueError("Nonempty unique source keys required")
        seen.add(uid)
        if included is True:
            mandatory.append(prime)
        elif included is None:
            optional.append(prime)
    n = len(mandatory)
    low_num = mandatory.count(True)
    high_num = n-mandatory.count(False)
    extra_low = len(optional)-optional.count(True)
    extra_high = len(optional)-optional.count(False)
    low = high = None
    status = "insufficient_scope"
    if n+len(optional):
        # If no mandatory units and every optional unit must be prime
        # (or nonprime), choose one to witness the nonempty extremum.
        low = [low_num,n+extra_low] if n+extra_low else [1,1]
        high = [high_num+extra_high,n+extra_high] if n+extra_high else [0,1]
        if scope_complete and n:
            if 5*low[0] > 3*low[1]:
                status = "above_for_all_variants"
            elif 5*high[0] <= 3*high[1]:
                status = "at_or_below_for_all_variants"
            else:
                status = "classification_sensitive"
        elif scope_complete:
            status = "possibly_empty"
    elif scope_complete:
        status = "no_counted_units"
    return dict(total_supplied=len(seen),required=n,optional=len(optional),excluded=len(seen)-n-len(optional),
                min_nonempty_share=low,max_nonempty_share=high,threshold=[3,5],scope_complete=scope_complete,
                status=status,source=HANDBOOK+"#page=55",official_compliance=None)


def associated_sections(lecture, entries, *, association_confirmed):
    """Unique child sections tied to one lecture. Compare exact starts and hour buckets separately."""
    _tri(association_confirmed)
    if not isinstance(lecture,str) or not lecture.strip():
        raise ValueError("One lecture identifier is required")
    by_start,by_hour = defaultdict(set),defaultdict(set)
    unresolved = set()
    for row in entries:
        if row["lecture"]!=lecture or not row["section"] or row["section"]==lecture:
            raise ValueError("Check membership")
        if not row["dates"] or not row["start"]:
            unresolved.add(row["section"])
            continue
        _clock(row["start"],row["end"])
        for d in row["dates"]:
            date.fromisoformat(d)
            by_start[d,row["start"]].add(row["section"])
            by_hour[d,row["start"][:2]].add(row["section"])
    def alerts(groups):
        return [dict(day=d,start=t,count=len(ids),sections=sorted(ids))
                for (d,t),ids in sorted(groups.items()) if len(ids)>10]
    same_start, same_hour = alerts(by_start),alerts(by_hour)
    if association_confirmed is not True:
        diagnosis = "unconfirmed_link"
    elif same_start:
        diagnosis = "over_ten_same_start"
    elif same_hour:
        diagnosis = "review_hour_definition"
    elif unresolved:
        diagnosis = "missing_dates"
    else:
        diagnosis = "no_observed_excess"
    return dict(lecture=lecture,status=diagnosis,unresolved=sorted(unresolved),same_start=same_start,
                same_hour=same_hour,source=HANDBOOK+"#page=55",official_compliance=None)


def audit(folder):
    from . import hopkins
    rows = [r for r in hopkins.sections(folder) if r["school"]==hopkins.SCHOOLS[0] and
            r["location"]=="Homewood Campus" and r["fixed"]]
    gaps = Counter()
    for row in rows:
        for part in row["intervals"]:
            review = slot(part["days"],part["start"],part["end"],part["component"])
            gaps[review["pattern"]] += 1
            for flag in ("prime_by_start","prime_any_overlap","prime_full_containment"):
                gaps[flag] += int(review[flag])
            gaps["prime_boundary_dependent"] += int(review["prime_consensus"] is None)
            gaps["outside_pool_window"] += int(not review["inside_general_pool_hours"])
    return dict(school_id="jhu.edu",term="2026-fall",school=hopkins.SCHOOLS[0],campus="Homewood Campus",
                observed="2026-12-26",source=hopkins.HOST,blocks=HANDBOOK+"#page=54",
                distribution=HANDBOOK+"#page=55",registration=FALL,units="section_meeting_rows",
                sections=len(rows),courses=len({r["course"] for r in rows}),
                intervals=sum(len(r["intervals"]) for r in rows),counts=dict(sorted(gaps.items())),
                verified_department_denominators=None,official_compliance=None)


def summary():
    return json.loads(DATA.read_text("utf8"))


def progress_rows():
    r = summary()
    yield dict(school_id="jhu.edu",term="2026-fall",scenario_id="ksas_patterns",
               run_id="ksas-reference-v1-20261226",evidence_type="real_partial",status="reference_only",
               blocker="unverified_department_units_graduate_courses_and_exemptions",
               artifact_path="university/policies/HOPKINS_RULES.md",
               coverage={k:r[k] for k in ("sections","courses","intervals","counts")})


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder",type=Path)
    parser.add_argument("--output",type=Path)
    opts = parser.parse_args()
    if opts.output and not opts.folder:
        parser.error("Specify the source folder")
    report = audit(opts.folder) if opts.folder else summary()
    text = json.dumps(report,ensure_ascii=False,indent=2)
    if opts.output:
        with opts.output.open("x",encoding="utf8") as stream:
            stream.write(text+"\n")
    else:
        print(text)
        if opts.folder and report!=summary():
            raise SystemExit("Check changes since publication")
