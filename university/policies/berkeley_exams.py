"""UC Berkeley Fall 2026 published exam times and linked teaching evidence.

Use local campus clock labels. Neither a published alternate nor an appointment
window demonstrates permission or a vacant seat. Keep primary exams unchanged.
"""
from __future__ import annotations

from collections import Counter
from datetime import date
from itertools import combinations
import json

from . import berkeley as b, berkeley_staff as staff, berkeley_windows as w

CHECKED = "2026-12-26"
GRID = "https://ue.berkeley.edu/node/699"
PERIODS = (("08:00","11:00"),("11:30","14:30"),("15:00","18:00"),("19:00","22:00"))
FIRST_FINAL = date(2026,12,14)
SOURCES = {
    "61A":"https://cs61a.org/fa26/syllabus/",
    "61A_calendar":"https://cs61a.org/fa26/",
    "47A":"https://cs61a.org/cs194-fa26/syllabus/",
    "61B":"https://fa26.datastructur.es/policies/exams/",
    "61C":"https://cs61c.org/fa26/exam/",
    "70":"https://www.eecs70.org/",
    "161":"https://fa26.cs161.org/policies/",
    "168":"https://fa26.cs168.io/resources/faqs/",
    "170":"https://cs170.org/policies/",
    "186":"https://cs186berkeley.net/",
    "186_policy":"https://cs186berkeley.net/syllabus/",
    "188":"https://inst.eecs.berkeley.edu/~cs188/fa26/policies/",
    "189":"https://eecs189.org/fa26/faq/",
}
CCNS = {"61A":"29147","61B":"29179","61C":"29121","70":"29086","161":"29080",
        "168":"28960","170":"29114","186":"29984","188":"29087","189":"29078","289A":"29182"}

# Date and clock labels as printed. A single event can have two course references.
_FIXED = {
    "61A":[("midterm_1","09-14","20:00","21:00"),("midterm_3","10-27","20:00","22:00"),
           ("final","12-18","11:30","14:30")],
    "61B":[("mini_midterm_1","09-23","20:00","21:20"),("midterm_2","11-04","20:00","22:00"),
           ("final","12-17","15:00","18:00")],
    "61C":[("final","12-14","11:30","14:30")],
    "70":[("midterm","10-15","19:00","21:00"),("final","12-18","19:00","22:00")],
    "161":[("midterm","10-08","19:00","21:00"),("final","12-18","11:30","14:30")],
    "168":[("midterm","10-22","19:00","21:00"),("final","12-16","08:00","11:00")],
    "170":[("midterm_1","10-01","20:00","22:00"),("midterm_2","11-05","19:00","21:00"),
           ("final","12-15","15:00","18:00")],
    "186":[("midterm_1","10-01","20:00","22:00"),("midterm_2","11-05","20:00","22:00"),
           ("final","12-17","19:00","22:00")],
    "188":[("midterm","10-19","19:00","21:00"),("final","12-17","15:00","18:00")],
    "189":[("midterm","10-20","17:00","18:30"),("final","12-17","11:30","14:30")],
}
_ALT = {
    ("61A","final"):("15:00","18:00","conflicting_final"),
    ("61C","final"):("14:30",None,"unavoidable_conflict"),
    ("161","final"):("14:30","17:30","cannot_take_regular"),
    ("168","midterm"):("21:00","23:00","cannot_take_regular"),
    ("168","final"):("11:00","14:00","cannot_take_regular"),
}


def _ymd(value):
    return date.fromisoformat("2026-"+value).isoformat()


def _key(r):
    return r["ccn"] or "syllabus/"+r["course"]+"/LEC/-"


def _period(day,start,end):
    offset = (date.fromisoformat(day)-FIRST_FINAL).days
    if not 0<=offset<5:
        return None
    return next((i for i,(a,b) in enumerate(PERIODS,1) if a<=start<end<=b),None)


def _alternative(code,role,day):
    pair = code,role
    if pair in _ALT:
        start,end,condition = _ALT[pair]
        return dict(date=day,start=start,end=end,condition=condition,source=SOURCES[code],authorized=None)
    if code in ("61B","186","188"):
        return dict(date=None,start=None,end=None,condition="request_review",
                    source=SOURCES.get(code+"_policy",SOURCES[code]),authorized=None)
    if pair==("161","midterm"):
        return dict(date=None,start=None,end=None,condition="none_offered",source=SOURCES[code],authorized=False)
    return None


def fixed_exams(*,include_previous=True):
    """One row per dated sitting. The joint CS 189/289A sitting is not doubled."""
    for code,events in _FIXED.items():
        labels = [code] if code!="189" else ["189","289A"]
        for role,mmdd,start,end in events:
            day = _ymd(mmdd)
            if start>=end:
                raise ValueError("Check event clock")
            yield dict(event_id="cs-"+code+"-"+role,course="COMPSCI "+code,
                       keys=[CCNS[l] for l in labels],courses=["COMPSCI "+l for l in labels],
                       date=day,start=start,end=end,role=role,source=SOURCES[code],
                       linkage="course_site_and_unique_lecture",checked=CHECKED,
                       alternative=_alternative(code,role,day),room=None,
                       clock_basis="course_site",grid_period=_period(day,start,end),grid_source=GRID)
    if include_previous:
        for r in w.fixed_exams():
            yield dict(event_id=_key(r)+"-"+r["role"]+"-"+r["date"],course=r["course"],
                       keys=[_key(r)],courses=[r["course"]],date=r["date"],start=r["start"],end=r["end"],
                       role=r["role"],source=r["source"],checked=CHECKED,linkage="previous_course_site",
                       alternative=None,room=r["room"],clock_basis=r["clock_basis"],
                       grid_period=_period(r["date"],r["start"],r["end"]),grid_source=GRID)


def _check_lectures():
    lectures = {r["key"]:r for r in staff.meetings() if r["component"]=="LEC"}
    for code,ccn in CCNS.items():
        if lectures[ccn]["course"]!="COMPSCI "+code:
            raise ValueError("Course key mismatch")
        if sum(r["course"]==lectures[ccn]["course"] for r in lectures.values())!=1:
            raise ValueError("Ambiguous lecture grouping")
    return lectures


def _intersection(a,b):
    return max(0,staff._minutes(min(a["end"],b["end"]))-staff._minutes(max(a["start"],b["start"])))


def _alternate_cut(alt,other):
    if alt and alt["date"]==other["date"] and alt["start"] and alt["end"]:
        return _intersection(alt,other)
    return None


def conflicts():
    """One candidate pair per event pair. Never attribute pairs to actual people."""
    lectures = _check_lectures()
    for a,c in combinations(fixed_exams(),2):
        if a["date"]!=c["date"] or set(a["courses"]) & set(c["courses"]):
            continue
        length = _intersection(a,c)
        if not length:
            continue
        left,right = lectures[a["keys"][0]],lectures[c["keys"][0]]
        common = set(left["days"]) & set(right["days"])
        weekly = _intersection(left,right) if common else 0
        yield dict(date=a["date"],left=a["event_id"],right=c["event_id"],
                   left_keys=a["keys"],right_keys=c["keys"],minutes=length,
                   recurring_lecture_overlap=bool(weekly),weekly_components_checked=False,
                   left_alternate_minutes=_alternate_cut(a["alternative"],c),
                   right_alternate_minutes=_alternate_cut(c["alternative"],a),
                   observed_student_conflict=None)


def linked_teaching():
    sections = {r["ccn"]:r for r in b.sections()}
    a,c = sections["29112"],sections["34649"]
    if (a["course"]!="COMPSCI 47A" or a["component"]!="SLF" or a["meetings"] or
            c["course"]!="COMPSCI 194" or c["section"]!="061A" or
            len(c["meetings"])!=1 or c["meetings"][0]["start"]!="10:00" or
            c["meetings"][0]["days"]!="F"):
        raise ValueError("Check course alias and clock")
    return dict(keys=[a["ccn"],c["ccn"]],courses=[a["course"],c["course"]],
                explicit_key=c["ccn"],single_offering_key=a["ccn"],shared_lecture=True,shared_exams=True,
                printed_lecture=c["meetings"][0],syllabus_end="11:00",first="2026-09-04",
                exclude=["2026-08-28"],last=None,shared_registration_quota=None,units=1,
                lab=False,discussion=False,final_minutes=60,final_required_for_pnp=False,
                lower_division_61a_credit_only=a["ccn"],source=SOURCES["47A"],checked=CHECKED)


def dated_notes():
    yield dict(course="COMPSCI 61A",key="29147",source=SOURCES["61A"],
               programming_experience_formally_required=False,placement_or_math_rule_changed=None)
    yield dict(course="COMPSCI 186",key="29984",source=SOURCES["186_policy"],
               alternate_request_lead_weeks=2,alternate_clock=None)


# Dates are inclusive published windows. A form opening is not an exam start.
_WINDOWS = [
    ("61C","quest","09-16","09-18","09-09","08:00",50,False),
    ("61C","quest","09-24","09-25","09-17","08:00",None,True),
    ("61C","midterm_1","10-28","10-30","10-21","08:00",50,False),
    ("61C","midterm_1","11-02","11-03","10-26","08:00",None,True),
    ("61C","midterm_2","11-09","11-13","11-02","08:00",50,False),
    ("61C","midterm_2","11-19","11-20","11-12","08:00",None,True),
    ("61A","midterm_2","10-05","10-09","09-28","18:00",None,False),
    ("61A","midterm_2","10-19","10-20",None,None,None,True),
    ("61A","midterm_2","11-05","11-06",None,None,None,True),
    ("61A","midterm_2","11-09","11-10",None,None,None,True),
]


def appointments(*,include_previous=True):
    """Unbooked assessment windows. CS 61A retakes are alternatives, not three tasks."""
    breaks = w.load_profiles()["berkeley.edu"]["calendar"]["breaks"]
    holidays = {t["first"] for t in breaks}
    for code,role,a,b,opens,clock,duration,retake in _WINDOWS:
        first,last = _ymd(a),_ymd(b)
        ccn = CCNS[code]
        gate = "cs-"+code+"-"+role+("-retake" if retake else "")
        known_center = code=="61C" or not retake
        yield dict(key=ccn,course="COMPSCI "+code,role=role,first=first,last=last,
                   event_id=gate+"-"+first,retake=retake,
                   alternatives_group=gate if retake else None,
                   source=SOURCES["61A_calendar" if code=="61A" else code],extra_source=SOURCES[code],
                   checked=CHECKED,form_opens=_ymd(opens) if opens else None,opens_clock=clock,
                   stated_minutes=duration,slot_minutes=60 if code=="61A" and not retake else None,
                   center_source=w.CBTF if known_center else None,
                   room="Moffitt 175" if code=="61C" else None,
                   nonteaching_dates_in_range=sorted(d for d in holidays if first<=d<=last),
                   slots=None,exact_bookable_dates=None)
    if include_previous:
        for r in w.appointments():
            if r["course"]=="COMPSCI 61A":
                # The November 5–6 retake was indexed in P60 and rechecked above.
                if (r["first"],r["last"])!=("2026-11-05","2026-11-06"):
                    raise ValueError("Review retake de-duplication")
                continue
            yield dict(r,key=_key(r),event_id=f"{_key(r)}-quiz-{r['number']}",retake=False,
                       alternatives_group=None,form_opens=None,opens_clock=None,slot_minutes=None,room=None)


def window_pairs(*,include_retakes=False):
    """Common calendar range only. No assumptions about bookable days or seat counts."""
    for a,c in combinations(appointments(),2):
        if not include_retakes and (a["retake"] or c["retake"]):
            continue
        if not a["center_source"] or c["center_source"]!=a["center_source"] or a["key"]==c["key"]:
            continue
        first,last = max(a["first"],c["first"]),min(a["last"],c["last"])
        if first<=last:
            yield dict(first=first,last=last,left=a["event_id"],right=c["event_id"],
                       left_key=a["key"],right_key=c["key"],same_slot=None,observed_shortage=None)


def summary():
    current = list(fixed_exams(include_previous=False))
    all_exams = list(fixed_exams())
    cuts = list(conflicts())
    windows = list(appointments())
    return dict(cs_course_labels=len(CCNS),cs_fixed_sittings=len(current),
                fixed_sittings=len(all_exams),fixed_role_counts=dict(Counter(r["role"] for r in all_exams)),
                finals_within_grid=sum(t["grid_period"] is not None for t in all_exams if t["role"]=="final"),
                alternatives_with_both_clocks=sum(bool((t["alternative"] or {}).get("end")) for t in current),
                overlapping_primary_pairs=len(cuts),
                overlap_despite_disjoint_lectures=sum(not t["recurring_lecture_overlap"] for t in cuts),
                overlap_pairs_with_timed_alternate=sum(0 in (p["left_alternate_minutes"],p["right_alternate_minutes"])
                                                       for p in cuts),
                main_windows=sum(not t["retake"] for t in windows),
                retake_windows=sum(t["retake"] for t in windows),
                center_window_pairs=len(list(window_pairs())),
                center_pairs_including_retakes=len(list(window_pairs(include_retakes=True))))


def progress_rows():
    yield dict(school_id="berkeley.edu",term="2026-fall",scenario_id="berkeley_fixed_exams",
               run_id="berkeley-exams-v1-20261226",evidence_type="real_partial",status="reference_only",
               artifact_path="university/policies/BERKELEY_EXAMS.md",
               blocker="course_level_times_without_students_or_alternate_confirmations",coverage=summary())


if __name__=="__main__":
    print(json.dumps(summary(),indent=2))
