"""Translate P82/P83, P85–P89 and P91 to a fixed list of dated, complete candidate packages."""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from itertools import product, combinations
from pathlib import Path

from ..campus.protocol import digest
from ..campus.runner import read
from ..policies import austin_notes as notes, austin_hb as hb
from ..policies import austin_neuro as path, austin_revisions as edits
from ..policies import austin_cs312 as cs, austin_tip as tip
from ..policies import austin_finals as exams, austin_updates as revisions
from . import holds
from .diagram import compile_graph

BASE=Path(__file__).parent
CFG=read(BASE/"neuro.json")
PLUS=read(BASE/"neuro_evidence.json")
EDITIONS=(*CFG["editions"],"syllabus")
# Smaller effective domains first. The original required slot is kept on each option.
ORDER=(2,0,1,4,3,5)


@dataclass(frozen=True,slots=True)
class Meeting:
    calendar:int
    start:int
    end:int
    site:str
    room:str


@dataclass(frozen=True,slots=True)
class Option:
    uid:str
    slot:int
    course:str
    credits:int
    periods:tuple[Meeting,...]
    final:tuple|None=None


@dataclass
class Study:
    edition:str
    rotation:str
    gap:int
    dates:tuple
    options:dict
    domains:tuple
    exclusions:dict
    source:str


def read_local(projection,annotations,index):
    rows=notes.sections(projection,annotations)
    docs=hb.sections(index)
    joined=list(hb.compare(rows,docs))
    if (Counter(r["status"] for r in joined)!={"both":647,"print_only":56,"document_only":24} or
            list(map(list,path.options()))!=CFG["slots"]):
        raise ValueError("Different source edition or advising path")
    return rows,docs


def conflict(a,b,gap):
    if not a.calendar&b.calendar:
        return False
    margin=gap if a.site!=b.site else 0
    return a.start<b.end+margin and b.start<a.end+margin


def compatible(a,b,gap):
    if a.final and b.final:
        day,s,e=a.final
        when,x,y=b.final
        if day==when and s<y and x<e:
            return False
    return not any(conflict(x,y,gap) for x in a.periods for y in b.periods)


def eligible(r):
    # Test each *actual* concurrent choice vector, never the union of options.
    flags={k:k in {"cns","ut_first_year"} for k in r["notice"]["required_flags"]}
    results=[path.screen(r,taking=tuple(codes),flags=flags,current_utma=70,chemistry="passed")
                  for codes in product(*CFG["slots"]) if r["course"] in codes]
    if not results or len({digest(v) for v in results})!=1:
        raise ValueError("This edition needs course-specific conditional routes")
    return results[0]


def edition_rows(rows,docs,edition):
    if edition not in EDITIONS:
        raise ValueError("No such edition")
    if edition=="syllabus":
        return edits.overlay(revisions.overlay(cs.overlay(rows,docs),docs))
    return rows if edition=="print" else edits.overlay(rows)


def prepare(rows,docs,edition,rotation,gap):
    if (gap not in CFG["transfer_after_printed_end"] or edition not in EDITIONS
            or rotation not in CFG["rotation"]):
        raise ValueError("Unregistered selection")
    match={(x["course"],x["unique"]) for x in docs}
    school=edition_rows(rows,docs,edition)
    table={u:(r["date"],r["start"],r["end"]) for r in exams.finals() for u in r["numbers"]}
    pending={r["unique"] for r in revisions.changes() if not r["eligible_for_default_overlay"]}
    scope=path.sections(school)
    lookup={c:i for i,slot in enumerate(CFG["slots"]) for c in slot}
    by_id=defaultdict(list)
    items=holds.split_rooms(holds.blocks(school),school,rotation)
    for b in items:
        if b.course in lookup:
            by_id[b.unique].append(b)
    dates=tuple(sorted({d for blocks in by_id.values() for b in blocks for d in b.dates}))
    encoding={day:1<<i for i,day in enumerate(dates)}
    domains=[[] for _ in CFG["slots"]]
    options={}
    excluded={}
    for r in scope:
        key,course=r["unique"],r["course"]
        check=eligible(r)
        reasons=set(check["failed"]+check["review"])
        if edition in ("index","syllabus") and (course,key) not in match:
            reasons.add("print_only")
        if edition=="syllabus" and key in pending:
            reasons.add("changed_lecture_unconfirmed_discussion")
        if tip.missing_corequisite([key]):
            # In this profile both eligible paired sections require an explicitly absent permission.
            if not all(path.SIGNATURE[u]=="tip_scholars" for u in tip.UGS):
                raise ValueError("Reconsider TIP eligibility")
            reasons.add("required_signature_ineligible")
        if list(cs.exam_conflicts(r)):
            reasons.add("cs312_exam")
        blocks=by_id[key]
        if not blocks or any(not b.timed or b.basis=="special_review" for b in blocks):
            reasons.add("missing_or_special_time")
        if r["unattached_rooms"] or any(not b.location for b in blocks):
            reasons.add("missing_or_ambiguous_room")
        if any(b.basis not in {"regular_projection","syllabus_weekly_projection","special_review"} for b in blocks):
            raise ValueError("Unreviewed date pattern")
        if not reasons:
            periods=tuple(Meeting(sum(encoding[d] for d in b.dates),b.start,b.end,*b.location) for b in blocks)
            if any(conflict(a,b,gap) for a,b in combinations(periods,2)):
                reasons.add("within_number_transfer")
        if reasons:
            excluded[key]=sorted(reasons)
        else:
            pos=lookup[course]
            options[key]=Option(key,pos,course,r["units"],periods,table.get(key))
            domains[pos].append(key)
    if len(options)+len(excluded)!=sum(path.COUNTS.values()):
        raise ValueError("Unreconciled print number")
    ordered=tuple(tuple(sorted(domains[i])) for i in ORDER)
    fixed=digest([[r["unique"],r["course"],r["units"],r["meetings"],r["notice"]] for r in scope])
    return Study(edition,rotation,gap,dates,options,ordered,excluded,fixed)


def diagram(study):
    o=study.options
    return compile_graph(study.domains,lambda i,j:compatible(o[i],o[j],study.gap))


def simultaneous(study):
    """One pool constraint per maximal set of overlapping registrations at a physical site."""
    groups=defaultdict(list)
    for uid,r in study.options.items():
        for m in r.periods:
            groups[m.site,m.room].append((m.calendar,m.start,m.end,uid))
    cliques=set()
    for rows in groups.values():
        dates=0
        for d,*_ in rows:
            dates|=d
        # Keep every distinct occupancy pattern. A half-open end releases its seat.
        patterns=set()
        while dates:
            day=dates & -dates
            dates-=day
            pattern=tuple((s,e,k) for dateset,s,e,k in rows if dateset&day)
            if pattern in patterns:
                continue
            patterns.add(pattern)
            for t in {s for s,_,_ in pattern}:
                active=frozenset(k for s,e,k in pattern if s<=t<e)
                if len(active)>1:
                    cliques.add(active)
    keep=[]
    for c in sorted(cliques,key=lambda x:(-len(x),sorted(x))):
        if not any(c<=x for x in keep):
            keep.append(c)
    return tuple(tuple(sorted(c)) for c in keep)


def route_load(study,path_ids):
    """Reserved timetable minutes only, over all candidate dates, never inferred homework."""
    events=defaultdict(list)
    for k in path_ids:
        for m in study.options[k].periods:
            v=m.calendar
            while v:
                anchor=v&-v
                v-=anchor
                events[anchor].append((m.start,m.end,m.site))
    peak=adjacent=continuous=gaps=lunch=changes=outside=0
    for day in events.values():
        day.sort()
        peak=max(peak,sum(e-s for s,e,_ in day))
        previous=None
        cursor=690
        has_lunch=False
        for a,b,site in day:
            outside+=max(0,min(b,540)-a)+max(0,b-max(1020,a))
            if min(840,a)-cursor>=30:
                has_lunch=True
            cursor=max(cursor,b)
            if previous is None:
                first=a
            else:
                s,e,old=previous
                delta=a-e
                if delta<(study.gap if site!=old else 0):
                    raise ValueError("Invalid route")
                adjacent+=int(delta<20 and e-s>=75 and b-a>=75)
                gaps+=int(delta>=90)
                changes+=int(site!=old)
                if delta>10:
                    first=a
            continuous=max(continuous,b-first)
            previous=(a,b,site)
        lunch+=int(not has_lunch and 840-cursor<30)
    return dict(peak=peak,adjacent=adjacent,continuous=continuous,days=len(events),
                long_gaps=gaps,missed_lunch=lunch,building_changes=changes,outside_9_17=outside)
