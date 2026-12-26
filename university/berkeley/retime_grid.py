"""Pre-term ECON 101A x ECON 140 redesign. Screen every registered joint clock pair."""
from __future__ import annotations

from functools import lru_cache
from itertools import product

from ..campus.protocol import digest
from ..campus.runner import read
from ..policies import berkeley_booking as booking,berkeley_room_audit as space
from ..policies import teaching_dates,load_profiles
from ..census.faculty_detail.extension import berkeley_econ_finals as exams
from .econ_grid import BASE,DESIGN,evidence

CFG=read(BASE/"retime.json")
TARGETS=("21868","21852")


def clock(t):
    return f"{t//60:02}:{t%60:02}"


def overlap(a,b):
    return a["date"]==b["date"] and a["start"]<b["end"] and b["start"]<a["end"]


@lru_cache(maxsize=1)
def finals():
    return {r["ccn"]:r["posted"] for r in exams.course_rows()}


@lru_cache(maxsize=1)
def observations():
    return list(space.meetings())


@lru_cache(maxsize=1)
def profile():
    return load_profiles()[CFG["school_id"]]


def slot(ccn,proposed=None):
    info=evidence()[0][ccn]
    m,=info["meetings"]
    original=proposed is None
    days,start,end=(m["days"],m["start"],m["end"]+int(m["end"]%30==29)) if original else (
        proposed["days"],proposed["start"],proposed["room_end"])
    spec=booking.slot(days,clock(start),clock(end),sis=False)
    term=profile()["calendar"]
    dates=teaching_dates(profile(),days,max(term["first"],m["first"] or term["first"]),
                          min(term["last"],m["last"] or term["last"]),start=clock(start),end=clock(end))
    final=finals()[ccn]
    if not original:
        if proposed["ccn"]!=ccn or m["room"]!=proposed["room"] or proposed["common_final"]!=(ccn=="21852"):
            raise ValueError("Different lecture or historical room constraint")
        guide=proposed["fall_2026_guideline"]
        if exams.guide_group(info["course"],days,start)!=guide["group"]:
            raise ValueError("Exam group changed")
        if proposed["common_final"]:
            if any(guide[k]!=final[k] for k in ("date","start","end")):
                raise ValueError("Changed common exam")
        else:
            final={**{k:guide[k] for k in ("date","start","end")},"rooms":final["rooms"]}
    span=end-start-10
    return dict(ccn=ccn,days=days,start=start,room_end=end,room=m["room"],dates=sorted(dates),
        slot_label="posted" if original else days+clock(start).replace(":",""),
        course=info["course"],frequency=len(days),weekly=len(days)*span,contact=len(dates)*span,
        standard=spec["standard"],final=final,terms=[] if original else proposed["historical_terms"],
        untimed_other=[] if original else proposed["coincident_credit_untimed_ccns"],
        credit_conflicts=[] if original else proposed["coincident_credit_other_known_conflicts"],
        own_discussions=[] if original else proposed["overlapping_own_discussions"])


def candidates():
    moves=list(space.moves())
    options=[]
    for k,n in zip(TARGETS,(7,6),strict=True):
        here=[slot(k)]+[slot(k,item) for item in moves if item["ccn"]==k]
        if len(here)!=n or len({(m["days"],m["start"],m["room_end"]) for m in here})!=n:
            raise ValueError("Missing or repeated historical alternative")
        periods={f"{year}-{semester}" for year in range(2023,2026) for semester in ("spring","fall")}
        periods.add("2026-spring")
        if any(not m["terms"] or not set(m["terms"])<=periods for m in here[1:]):
            raise ValueError("Outside the frozen historical terms")
        options.append(here)
    return options


def screen(pair,initial):
    reasons={}
    current=dict(finals())
    for c in pair:
        current[c["ccn"]]=c["final"]
    for new,posted in zip(pair,initial,strict=True):
        k=new["ccn"]
        failures=[]
        for field in ("frequency","weekly","contact","room"):
            if new[field]!=posted[field]:
                failures.append(field)
        if new["slot_label"]!="posted" and new["standard"] is not True:
            failures.append("nonstandard")
        for r in observations():
            if r["ccn"] in TARGETS or r["room"]!=new["room"]:
                continue
            if (set(r["candidate_dates"])&set(new["dates"]) and
                 r["start"]<new["room_end"] and new["start"]<r["room_end"]):
                failures.append("room:"+r["ccn"])
        if new["credit_conflicts"]:
            failures.append("known_staff")
        exam=current[k]
        for ref,other in current.items():
            if ref!=k and other and overlap(exam,other) and set(exam["rooms"])&set(other["rooms"]):
                failures.append("exam_room:"+ref)
        if failures:
            reasons[k]=sorted(set(failures))
    return reasons


@lru_cache(maxsize=1)
def design():
    choices=candidates()
    original=tuple(c[0] for c in choices)
    rows={}
    for pair in product(*choices):
        key="__".join(x["slot_label"] for x in pair)
        reasons=screen(pair,original)
        rows[key]=dict(pair=pair,reasons=reasons,admitted=not reasons)
    if len(rows)!=42 or not rows["posted__posted"]["admitted"]:
        raise ValueError("Missing complete cross-product or invalid posted control")
    return rows


def exam_compatible(group,option):
    current=dict(finals())
    current.update({x["ccn"]:x["final"] for x in option["pair"]})
    tests=[current[evidence()[1][code]["lecture_ccn"]] for code in group]
    if len(tests)==1:
        return True
    if any(t is None for t in tests):
        raise ValueError("An unidentified exam cannot be treated as a free period in a pair")
    return not overlap(*tests)


def fingerprint():
    return digest([CFG,design(),finals(),observations(),profile(),DESIGN])


if __name__=="__main__":
    for key,row in design().items():
        print(key,row["reasons"] or "KEEP")
