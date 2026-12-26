"""Reconstruct a proposed ECON calendar, timetable, eligibility and personal deltas from observations."""
from __future__ import annotations

from collections import Counter,defaultdict
from datetime import date,timedelta
from fractions import Fraction
from functools import lru_cache
from itertools import combinations,product

from ..campus.protocol import digest
from ..policies import berkeley_staff
from ..census.faculty_detail.extension import berkeley_econ_finals as finals
from .econ_grid import evidence,cohort,DESIGN
from .econ_check import distribution,stats,resources,eligible,compare
from .retime_grid import CFG,TARGETS,design,profile,observations


@lru_cache(maxsize=12)
def rebuild(policy,trial):
    proposal=design()[trial]
    if not proposal["admitted"]:
        raise ValueError("Excluded time")
    calendar=profile()["calendar"]
    if calendar["overrides"] or calendar["windows"]:
        raise ValueError("Reconsider dates for this edition")
    first,last=(date.fromisoformat(calendar[k]) for k in ("first","last"))
    term=[first+timedelta(days=i) for i in range((last-first).days+1)]
    orig,limits,_,_=resources(policy)
    moved={k:list(v) for k,v in orig.items()}
    meetings=defaultdict(list)
    sessions={r["ccn"]:r["posted"] for r in finals.course_rows()}
    label={r["ccn"]:r["staff_keys"] for r in berkeley_staff.credits() if r["pool"]=="econ"}
    if tuple(r["ccn"] for r in proposal["pair"])!=TARGETS:
        raise ValueError("Changed section")
    known={(k["course"],k["days"],k["start"],k["room_end"]):k for k in finals.historical_slot_guidelines()}
    changed=set()
    for p in proposal["pair"]:
        k=p["ccn"]
        source=evidence()[0][k]
        m,=source["meetings"]
        length=p["room_end"]-p["start"]-10
        if (m["room"]!=p["room"] or source["course"]!=p["course"]
                or len(m["days"])!=len(p["days"]) or length!=orig[k][0][2]-orig[k][0][1]):
            raise ValueError("Room, duration or frequency changed")
        if p["slot_label"]!="posted":
            guide=known[p["course"],p["days"],p["start"],p["room_end"]]["fall_2026_guideline"]
            if p["course"] not in finals.COMMON:
                sessions[k]={**sessions[k],**{v:guide[v] for v in ("date","start","end")}}
            changed.add(k)
        elif (p["days"],p["start"])!=(m["days"],m["start"]):
            raise ValueError("Changed control")
        if sessions[k]!=p["final"]:
            raise ValueError("Wrong final exam or location")
        dates=[]
        for d in term:
            s=d.isoformat()
            if "MTWRFSU"[d.weekday()] not in p["days"] or not m["first"]<=s<=m["last"]:
                continue
            if not any(b["first"]<=s<=b["last"] for b in calendar["breaks"]):
                dates.append(s)
        if len(dates)!=len(orig[k]) or sorted(p["dates"])!=dates:
            raise ValueError("Contact minutes changed")
        for hold in observations():
            if hold["ccn"] in TARGETS or hold["room"]!=m["room"]:
                continue
            if (max(hold["start"],p["start"])<min(hold["room_end"],p["room_end"])
                    and any(d in hold["candidate_dates"] for d in dates)):
                raise ValueError("Existing external room hold")
        moved[k]=[(d,p["start"]+10,p["room_end"],m["room"].rsplit(" ",1)[0],p["course"]) for d in dates]
    for k,v in moved.items():
        for token in label[k]:
            meetings[token].extend(v)
    blocked=set()
    for (k,a),(j,b) in combinations(sessions.items(),2):
        if not a or not b or a["date"]!=b["date"] or max(a["start"],b["start"])>=min(a["end"],b["end"]):
            continue
        if set(a["rooms"])&set(b["rooms"]) and {k,j}&set(TARGETS):
            raise ValueError("Exam room overlap")
        if set(label[k])&set(label[j]) and {k,j}&changed:
            raise ValueError("Exam instructor clash")
        blocked.add(frozenset((k,j)))
    return moved,limits,dict(meetings),blocked,sorted(k for k,v in sessions.items() if not v),changed


def paired(a,b):
    if set(a)!=set(b):
        raise ValueError("Changed protected population")
    axes=compare(a,b)["metrics"]
    harm=sum(any(b[i][k]>a[i][k] for k in ("peak","adjacent")) for i in a)
    return dict(count=len(a),harmed=harm,metrics=axes)


@lru_cache(maxsize=48)
def teachers(policy,gap,trial):
    before=resources(policy)[2]
    after=rebuild(policy,trial)[2]
    if {k:sum(v[2]-v[1] for v in spans) for k,spans in before.items()}!={
        k:sum(v[2]-v[1] for v in spans) for k,spans in after.items()}:
        raise ValueError("Teacher identity or term contact totals changed")
    old={k:stats(row,gap) for k,row in before.items()}
    new={k:stats(row,gap) for k,row in after.items()}
    if any(v is None for v in new.values()):
        return None
    return {**paired(old,new), "changed":sum(sorted(before[k])!=sorted(v) for k,v in after.items()),
            "missing":resources(policy)[3]["missing_credit_label"],"events":digest(after)}


@lru_cache(maxsize=1100)
def menu(group,policy,gap,trial):
    classes,courses=evidence()
    events,caps,_,blocked,unscheduled,_=rebuild(policy,trial)
    lectures=[courses[c]["lecture_ccn"] for c in group]
    if any(frozenset(pair) in blocked for pair in combinations(lectures,2)):
        return {}
    if len(lectures)>1 and set(lectures)&set(unscheduled):
        raise ValueError("Missing exam on a paired path")
    options=[]
    for k in lectures:
        rows=sorted(ccn for ccn,x in classes.items() if x["component"]=="DIS" and x["parent"]==k)
        options.append(rows or [k])
    out={}
    for keys in product(*options):
        ids=sorted(set(keys)|set(lectures))
        if all(caps[k]>0 for k in ids):
            data=stats([item for k in ids for item in events[k]],gap)
            if data is not None:
                out["+".join(keys)]=(ids,data)
    return out


def damage(old,new):
    return any(new[k]>old[k] for k in ("peak","adjacent"))


def enc(n,added,harmed,components):
    return (added*(n+1)-harmed)*(2*n+1)-components


def check(case,trial,mode,original,answer):
    p,gap=case["policy"],case["gap"]
    pop=cohort(case["pair_share"])
    if (len(answer)!=len(original) or len(pop)!=case["N"] or len(pop)!=len(answer)
            or digest(pop)!=case["roster_hash"] or mode not in CFG["policies"]):
        raise ValueError("Missing original or modified request")
    _,caps,_,_,unscheduled,changed=rebuild(p,trial)
    staff=teachers(p,gap,trial)
    if staff is None or mode=="load_guard" and staff["harmed"]:
        raise ValueError("Teacher time or individual guard violated")
    seats=Counter()
    n,before,k=Counter(),Counter(),Counter()
    active={}
    left={}
    right={}
    changed_disc=changed_ids=changed_lecture=days_changed=0
    achieved_credits=0
    courses=evidence()[1]
    for (u,group,_),old,new in zip(pop,original,answer,strict=True):
        n[group]+=1
        if type(new) is not str or (old and not new):
            raise ValueError("Invalid or dropped assignment")
        if not new:
            continue
        legal=menu(group,p,gap,trial)
        if new not in legal:
            raise ValueError("Component, room, clock, final or travel conflict")
        ids,loads=legal[new]
        seats.update(ids)
        if any(seats[j]>caps[j] for j in ids):
            raise ValueError("Seat overrun")
        active[u]=loads
        k[group]+=1
        achieved_credits+=sum(courses[c]["units"] for c in group)
        if old:
            before[group]+=1
            left[u]=eligible(group,gap,p)[0][old][1]
            right[u]=loads
            changed_disc+=sum(a!=b for a,b in zip(old.split("+"),new.split("+"),strict=True))
            changed_lecture+=int(bool(changed.intersection(ids)))
            changed_ids+=int(old!=new or bool(changed.intersection(ids)))
            days_changed+=int(loads["days"]!=left[u]["days"])
    people=paired(left,right)
    if mode=="load_guard" and people["harmed"]:
        raise ValueError("Student guard violated")
    groups=[dict(courses=list(g),N=n[g],before=before[g],K=k[g],met=100*k[g]>=95*n[g],
                 missing=n[g]-k[g],legal_choices=len(menu(g,p,gap,trial))) for g in sorted(n)]
    worst=min(groups,key=lambda x:Fraction(x["K"],x["N"]))
    gain=len(active)-len(left)
    if sum(len(g)*amount for g,amount in n.items())!=DESIGN["expected_registrations"]:
        raise ValueError("Demand changed")
    return dict(K=len(active),N=len(pop),original=sum(before.values()),added=gain,groups=groups,
            worst=worst,groups_below=sum(not r["met"] for r in groups),met=100*len(active)>=95*len(pop),
            served_credits=achieved_credits,student=people,teachers=staff,hard_violations=0,
            student_peak=distribution(v["peak"] for v in active.values()),
            changed_ids=changed_ids,changed_discussions=changed_disc,changed_lecture=changed_lecture,
            changed_days=days_changed,unscheduled_finals=unscheduled,lost=0,
            objective=enc(len(pop),gain,people["harmed"],changed_disc),
            assignment_hash=digest(answer),seat_use=digest(sorted(seats.items())))
