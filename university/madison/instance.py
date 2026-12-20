"""Build the registered UW FIG development exercise from de-identified public facts.

Rooms, times and FIG enrollment sets have source identifiers. All demand, supply
availability, permission, instructor posts and walking times are assumptions.
"""
from __future__ import annotations
from collections import Counter, defaultdict
from itertools import combinations

from ..campus.choices import minute, occurrence
from ..campus.fixtures import building, section, person, option, staff, course, slot
from ..campus.protocol import digest
from ..campus.schema import validate
from .registration import inputs, cases, DESIGN, SCHOOL


def tag(fig):
    return f"FIG-{fig.zfill(2)}"


def time_string(x):
    return f"{x//60:02}:{x%60:02}"


def subject(label):
    parts=label.rsplit(" ",1)
    return parts[0] if parts[-1].isdigit() else label


def conflicts(a,b,slack):
    return (not set(a["days"]).isdisjoint(b["days"]) and
            a["end"]+slack>b["start"] and b["end"]+slack>a["start"])


def structure(groups):
    records={}
    choices=defaultdict(dict)
    provenance=[]
    pools=[]
    reserve=DESIGN["reservation_per_group"]
    for g in groups:
        label=tag(g["fig"])
        for s in g["slots"]:
            cid=s["course"]
            alternatives=[]
            for a in s["alternatives"]:
                members=[]
                for c in a["components"]:
                    if c["status"]=="optional_discussion":
                        # Explicitly optional, no assigned time. Kept in provenance.
                        continue
                    kind=c["kind"] or "UNTYPED"
                    key=(cid,a["language"],kind,c["section"])
                    rec=records.setdefault(key,dict(id=f"F{len(records)+1:03d}",cid=cid,kind=kind,
                               original=c,language=a["language"],figs=[]))
                    if rec["original"]!=c or label in rec["figs"]:
                        raise ValueError("Inconsistent or repeated FIG placement identity")
                    rec["figs"].append(label)
                    members.append(rec["id"])
                if not members:
                    raise ValueError("No enrollment component")
                alternatives.append(members)
                sets=choices[cid]
                row=sets.setdefault(tuple(sorted(members)),dict(id=f"E{len(sets)+1:02d}",
                    sections=members,credits=s["credits"],any_tags=[],
                    source="https://figs.wisc.edu/26fig01/ / table 76 / see FIG mapping"))
                if row["credits"]!=s["credits"]:
                    raise ValueError("Inconsistent component credit")
                row["any_tags"].append(label)
            if len(alternatives)>1:
                if any(len(ids)!=1 for ids in alternatives):
                    raise ValueError("Reservation pool needs a unique counting unit")
                pools.append(dict(id=label+"-alternatives",sections=[x[0] for x in alternatives],
                    capacity=reserve,source="One simulated FIG reservation across listed language choices"))
            provenance.append(dict(fig=label,course=cid,class_number=s["class_number"],
                required=s["required"],permission=g["restriction"],service_hours=g["community_hours"],
                credits=s["credits"],alternatives=alternatives,
                optional_discussion=any(c["status"]=="optional_discussion"
                         for a in s["alternatives"] for c in a["components"])))
    kinds={rec["id"]:rec["kind"] for rec in records.values()}
    courses=[]
    for cid,sets in choices.items():
        kinds_by_set=[{kinds[n] for n in key} for key in sets]
        base=set.intersection(*kinds_by_set)
        all_kinds=set.union(*kinds_by_set)
        courses.append(course(cid,components=sorted(base),additional_components=sorted(all_kinds-base),
                        credits=min(r["credits"] for r in sets.values()),registration_sets=list(sets.values())))
    return list(records.values()),courses,pools,provenance


def resource_book(records,facility,profile):
    rooms=sorted([r for r in facility if r["service"]=="In Service"],
                 key=lambda r:(r["capacity"],r["building"],r["room_id"]))
    space=defaultdict(list)
    faculty=defaultdict(list)
    periods={}
    posts=[]
    patterns={}
    assigned={}
    blocked={}
    reserve=DESIGN["reservation_per_group"]

    def add_period(t):
        key=(t["days"],t["start"],t["end"])
        if key not in periods:
            pid=f"P{len(periods)+1:03d}"
            item=slot(t["days"],time_string(t["start"]),time_string(t["end"]))
            contact=len(occurrence(item,profile["calendar"]))*(t["end"]-t["start"])
            if not contact:
                raise ValueError("Empty teaching period")
            periods[key]=pid,contact
            patterns[pid]=[item]
        return periods[key]

    def order(rec):
        t=rec["original"]
        dur=(t["end"]-t["start"])*len(t["days"]) if t["status"]=="timed" else 0
        return -len(rec["figs"]),-dur,rec["id"]

    for rec in sorted(records,key=order):
        sid=rec["id"]
        t=rec["original"]
        causes=[]
        if t["status"]!="timed":
            causes.append(t["status"])
        if rec["kind"]=="LAB":
            causes.append("specialized_room_unverified")
        if causes:
            blocked[sid]=causes
            continue
        seats=len(rec["figs"])*reserve
        room=next((r for r in rooms if r["capacity"]>=seats and
                   all(not conflicts(t,u,0) for u in space[r["room_id"]])),None)
        if room is None:
            blocked[sid]=["no_fixed_room"]
            continue
        space[room["room_id"]].append(t)
        pool=faculty[subject(rec["cid"]),rec["kind"]]
        picked=next((x for x in pool if all(not conflicts(t,u,35) for u in x[1])),None)
        if picked is None:
            post=staff(f"POST-{len(posts)+1:03d}",[],max_minutes=0,max_sections=0)
            posts.append(post)
            picked=(post,[])
            pool.append(picked)
        teacher,meetings=picked
        meetings.append(t)
        pid,contact=add_period(t)
        teacher["max_minutes"]+=contact
        teacher["max_sections"]+=1
        if rec["cid"] not in teacher["qualified"]:
            teacher["qualified"].append(rec["cid"])
        assigned[sid]=(teacher["id"],room["room_id"],pid,contact,seats)

    observed={x[1] for x in assigned.values()}
    ledger=[building(r["room_id"],r["capacity"],r["building"],"Madison",["general"])
            for r in rooms if r["room_id"] in observed]
    catalogue={}
    for rec in records:
        sid=rec["id"]
        if sid not in assigned:
            continue
        post,rid,pid,contact,seats=assigned[sid]
        room_ids=[rid]
        other=next((r["id"] for r in ledger if r["capacity"]>=seats and r["id"]!=rid),None)
        if other:
            room_ids.append(other)
        periods_supported=[pid]
        t=rec["original"]
        if rec["kind"] in ("SEM","DIS") and t["section"] is not None:
            times=sorted({minute(x["start"]) for x in profile["templates"]
                          if x["days"]==t["days"] and minute(x["end"])-minute(x["start"])==t["end"]-t["start"]})
            for alt in (max((v for v in times if v<t["start"]),default=None),
                        min((v for v in times if v>t["start"]),default=None)):
                if alt is not None:
                    ap,mins=add_period(dict(days=t["days"],start=alt,end=alt+t["end"]-t["start"]))
                    if mins==contact:
                        periods_supported.append(ap)
        options=[]
        for i,period in enumerate(periods_supported):
            for j,room in enumerate(room_ids):
                opts=option(f"t{i}r{j}",period,room,post,seats)
                options.append(opts)
        catalogue[sid]=options
    return posts,ledger,patterns,catalogue,blocked


def build(case="reference"):
    known={v["id"]:v for v in cases()}
    if isinstance(case,str):
        case=known[case]
    elif case!=known[case["id"]]:
        raise ValueError("Unregistered FIG conditions")
    groups,facility,p=inputs()
    records,courses,pools,provenance=structure(groups)
    posts,ledger,patterns,placements,blocked=resource_book(records,facility,p)
    buildings=sorted({r["building"] for r in ledger})
    travel={x:{y:case["interbuilding_minutes"] for y in buildings if y!=x} for x in buildings}
    sections=[]
    for rec in records:
        sid=rec["id"]
        t=rec["original"]
        scheduled=sid in placements
        status="scheduled" if scheduled else ("tba" if t["status"]!="timed" else "arranged")
        high=case["intensity"]=="duration" and t["status"]=="timed" and t["end"]-t["start"]>=115
        row=section(sid,rec["cid"],placements.get(sid,[]),rec["kind"],4 if high else 3,
                    required=scheduled,status=status,features=["lab" if rec["kind"]=="LAB" else "general"],
                    reserves={x:DESIGN["reservation_per_group"] for x in rec["figs"]})
        row["intensity_source"]="FIG development proxy / "+case["intensity"]
        sections.append(row)
    students=[]
    for g in groups:
        label=tag(g["fig"])
        slots=[s for s in g["slots"] if s["required"] or case["optional"]=="all"]
        total=sum(s["credits"] for s in slots)
        if total not in g["credits"]:
            raise ValueError("Credits differ from the FIG total")
        block=dict(id="FIG",requests=[f"R{i+1}" for i in range(len(slots))],
                   source="https://figs.wisc.edu/choose/")
        for i in range(case["each"]):
            students.append(person(f"W{g['fig'].zfill(2)}-{i+1:02d}",[s["course"] for s in slots],
                majors=[],disciplines=[],year="1",campus="Madison",tags=[label,"admitted"],
                min_credits=total,max_credits=total,atomic_requests=[block]))
    doc=dict(schema="campus-1",school_id=SCHOOL,term=DESIGN["term"],scenario_id="fig-"+case["id"],
             evidence_type=DESIGN["evidence_type"],population=dict(enrolled_count=None,synthetic_count=len(students)),
             patterns=patterns,calendar=p["calendar"],travel=travel,rooms=ledger,teachers=posts,
             courses=courses,sections=sections,seat_pools=pools,students=students,
             published={sid:entries[0]["id"] for sid,entries in placements.items()},
             fig=dict(design_sha256=digest(DESIGN),case=case,blocked=blocked,
                      registrations=provenance,components=records,
                      caveat="Conditional admissions and general-room availability. No observed student demand, "
                             "instructor identities, outside seat use, actual walks or service hours timetable."))
    validate(doc)
    return doc


def pairs(doc):
    """Check projected course-pair multiplicity independently against source rows."""
    groups,_,_=inputs()
    case=doc["fig"]["case"]
    def expand(labels):
        return combinations(sorted(labels),2)
    base=Counter(q for g in groups for q in expand(s["course"] for s in g["slots"]
                  if s["required"] or case["optional"]=="all"))
    realized=Counter(q for student in doc["students"] for q in expand(
                     req["courses"][0] for req in student["requests"]))
    if {q:case["each"]*v for q,v in base.items()}!=realized:
        raise ValueError("Projected pair incidence changed")
    return [(*q,n,realized[q]) for q,n in sorted(base.items())]
