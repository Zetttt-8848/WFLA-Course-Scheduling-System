"""Fall 2026 Berkeley engineering example 44: examinations and Physics coupling.

All margins are public aggregates. No individual links are constructed.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import re

from . import berkeley as campus, berkeley_discussions as math, berkeley_extension as prior
from university.census.faculty_detail.extension import berkeley_physics as physics

FILE = Path(__file__).with_name("berkeley-linked-finals.json")
DIGEST = "80dd9c4c176b41e349eb085fe2c97220c609b60b61545cb19b7051f7e323f2b9"
CHECKED = "2026-12-26"
ENROLL = "https://physics.berkeley.edu/academics/enrollment"
PHYSICS = "PHYSICS 7B"
CS = "COMPSCI 61B"
EXAMPLE = ("22957","22909","22908")


def _load():
    text = FILE.read_text(encoding="utf8")
    if sha256(text.encode()).hexdigest() != DIGEST:
        raise ValueError("Check public panel and exam evidence")
    return json.loads(text)


def _rows():
    return {r["class_number"]:r for r in physics.class_rows() if r["course"]==PHYSICS}


def reverse_checks():
    """A reverse panel lists siblings. It does not itself prove a specific pair."""
    rows = _rows()
    for lab, panel in _load()["reverse_panels"].items():
        entry = rows[lab]
        lecture = entry["lecture_number"]
        expected = {k for k,v in rows.items() if k!=lab and v["lecture_number"]==lecture}
        observed = panel["linked_ccns"]
        if (entry["associated_url"]!=panel["source"] or entry["kind"]!="LAB"
                or set(observed)!=expected or len(set(observed))!=len(observed)):
            raise ValueError("Unexpected reverse panel")
        yield dict(lab_ccn=lab,lecture_ccn=lecture,source=panel["source"],
                   associated_ccns=observed,discussion_ccns=[k for k in observed if rows[k]["kind"]=="DIS"],
                   unique_discussion_from_panel=None)


def _supports(graph):
    """Count bijections and support for each edge via suffix and prefix counts."""
    left = sorted(graph,key=lambda k:(len(graph[k]),k))
    right = sorted({x for choices in graph.values() for x in choices})
    if len(right)!=len(left):
        return 0,{}
    bits = {key:1<<j for j,key in enumerate(right)}

    @lru_cache(maxsize=None)
    def count(i,used):
        if i == len(left):
            return 1
        return sum(count(i+1,used|bits[x]) for x in graph[left[i]] if not used & bits[x])

    support = Counter()
    prefix = {0:1}
    for i,u in enumerate(left):
        next_prefix = defaultdict(int)
        for used,multiplicity in prefix.items():
            for v in graph[u]:
                if not (bits[v]&used):
                    after = used|bits[v]
                    n = count(i+1,after)
                    if n:
                        next_prefix[after] += multiplicity
                        support[(u,v)] += multiplicity*n
        prefix = next_prefix
    return count(0,0),dict(support)


def matchings(*,use_margins=True,fix_example=True):
    """Within each lecture, assume a single bijection of LAB to DIS.

    Each row describes the marginal support of ONE edge. Combining arbitrary
    edges from different completions need not yield an admissible mapping.
    """
    rows = _rows()
    for lecture,p in rows.items():
        if p["kind"] != "LEC":
            continue
        def subset(kind):
            return {k:r for k,r in rows.items() if r["kind"]==kind and r["lecture_number"]==lecture}
        labs,dis = subset("LAB"),subset("DIS")
        if not labs or len(labs) != len(dis):
            raise ValueError("Bijection assumption unsupported")
        for pool in (labs,dis):
            if (sum(r["enrolled"] for r in pool.values())!=p["enrolled"] or
                    any(r["enrolled"]<=0 or any(physics.clashes(p,r)) for r in pool.values())):
                raise ValueError("Review aggregate and clock support")
        graph = {}
        for i,a in labs.items():
            graph[i] = [j for j,b in dis.items()
                        if not (fix_example and (i==EXAMPLE[1]) != (j==EXAMPLE[2]))
                        and (not use_margins or a["enrolled"]==b["enrolled"])
                        and not any(physics.clashes(a,b))]
        total,support = _supports(graph)
        if not total:
            raise ValueError("No bijection consistent with the assumptions")
        for (i,j),n in sorted(support.items()):
            yield dict(course=PHYSICS,lecture_ccn=lecture,lab_ccn=i,discussion_ccn=j,
                       keys=(lecture,i,j),source=p["url"],panel=p["associated_url"],
                       complete_matchings=total,supporting_matchings=n,forced=n==total,
                       same_digits=labs[i]["section"][:-1]==dis[j]["section"][:-1],
                       explicit_example=(lecture,i,j)==EXAMPLE,
                       matched_margins=use_margins,condition_on_example=fix_example,
                       units=4,section_limits=(p["limit"],labs[i]["limit"],dis[j]["limit"]),
                       actual_pairing_confirmed=True if (lecture,i,j)==EXAMPLE else None,
                       actual_enrollment_authorization=None)


def physics_options(basis="example"):
    """Separate explicit evidence, conditional implications and numbering extrapolation."""
    if basis not in {"example","conditional","same_digits"}:
        raise ValueError("Use example, conditional or same_digits")
    for edge in matchings():
        if (edge["explicit_example"] or basis=="conditional" and edge["forced"]
                or basis=="same_digits" and edge["same_digits"]):
            label = ("explicit_example" if edge["explicit_example"] else
                     "conditional_margin_bijection" if edge["forced"] else "same_digits_extrapolation")
            yield dict(edge,basis=label,entry=edge["lab_ccn"],lab_room=None)


def enrollment_rules():
    return dict(source_by_lecture={r["class_number"]:r["url"] for r in _rows().values() if r["kind"]=="LEC"},
                general_faq=ENROLL,term_specific_entry="LAB",automatic_components=("DIS","LEC"),
                general_entry="LEC",general_and_term_instructions_differ=True,
                attend_lab_and_discussion_to_avoid_drop_weeks=(1,2),
                switching_allowed=False,waitlist_is_enrollment=False,conflict_override=False,
                prerequisite_check_required=True,individual_clearance=None)


def _final(item):
    """Split the displayed date and clocks, checking the separate list of rooms."""
    m = re.fullmatch(r"([A-Z]{3}), DECEMBER (\d\d)TH (\d\d):(\d\d) ([ap]m) - "
                     r"(\d\d):(\d\d) ([ap]m) (.+)",item["final"])
    if not m:
        raise ValueError("Review exam display")
    weekday,day,h1,m1,a1,h2,m2,a2,label = m.groups()
    when = date(2026,12,int(day))
    if (weekday!="MON TUE WED THU FRI SAT SUN".split()[when.weekday()]
            or " ".join(item["rooms"])!=label):
        raise ValueError("Review exam date and rooms")
    def clock(h,m,a):
        if not 1<=int(h)<=12 or int(m)>=60:
            raise ValueError("Invalid clock")
        return (int(h)%12 + (12 if a=="pm" else 0))*60 + int(m)
    start,stop = clock(h1,m1,a1),clock(h2,m2,a2)
    if stop <= start:
        raise ValueError("Reversed exam")
    return dict(date=when.isoformat(),start=math._clock(start),end=math._clock(stop),
                duration_minutes=stop-start,rooms=item["rooms"])


def finals():
    """All seven official finals of this four-course selection, one per lecture."""
    for row in math.finals():
        yield dict(row,keys=[row["ccn"]],tentative=False)
    spaces = math._spaces()
    spaces["North Gate 105"] = (146,"https://odac.berkeley.edu/navigating-berkeley/classrooms/105-north-gate")
    spaces["Wurster 102"] = (61,"https://classrooms.berkeley.edu/classroom-database/wurster-0102")
    inconsistent = {r["room"]:r["url"] for r in campus.inventory() if r["standard_above_maximum"]}
    data = _load()
    old = next(r for r in prior.fixed_exams() if r["course"]==CS and r["role"]=="final")
    for item in data["finals"]:
        r = item["row"]
        ccn = r["class_number"]
        full = _final(item)
        if r["course"]==CS:
            if old["keys"]!=[ccn] or any(old[k]!=full[k] for k in ("date","start","end")):
                raise ValueError("CS 61B final mismatch")
        elif r["course"]!=PHYSICS or ccn not in ("22957","22958"):
            raise ValueError("Unexpected final")
        places = full["rooms"]
        yield dict(**full,course=r["course"],ccn=ccn,keys=[ccn],role="final",
                   room=None,room_split=None,exam_seating_capacity=None,
                   room_sources={k:(inconsistent[k] if k in inconsistent else spaces[k][1]) for k in places},
                   room_nominal={k:None if k in inconsistent else spaces[k][0] for k in places},
                   source=r["url"],corroboration=old["source"] if r["course"]==CS else None,
                   clock_basis="published",additional_slot=True,checked=CHECKED,tentative=False)


def fixed_exams(*,include_tentative=False):
    """Table 44 only. Retain unknown midterms and opt-in tentative Physics events."""
    yield from finals()
    for event in math.fixed_exams():
        if event["role"]!="final":
            yield dict(event,keys=[event["ccn"]],tentative=False)
    rooms = {item["row"]["class_number"]:item["tentative_room_labels"] for item in _load()["finals"]}
    for event in prior.fixed_exams(include_tentative=include_tentative):
        if event["course"] not in (PHYSICS,CS) or event["role"]=="final":
            continue
        (ccn,) = event["keys"]
        parts = rooms[ccn]
        labels = parts[int(event["role"][-1])-1] if parts else None
        yield dict(event,ccn=ccn,tentative=bool(event["tentative"]),additional_slot=True,
                   room_labels=labels,exam_seating_capacity=None)


def summary():
    out = {}
    for param in (False,True):
        for row in matchings(use_margins=param):
            ccn = row["lecture_ccn"]
            group = out.setdefault(ccn,dict(conditional_edges=0,forced_with_margins=0))
            if param:
                group["conditional_matchings"] = row["complete_matchings"]
                group["conditional_edges"] += 1
                group["forced_with_margins"] += int(row["forced"])
            else:
                group["clock_and_example_matchings"] = row["complete_matchings"]
    return dict(checked=CHECKED,lecture_groups=out,explicit_examples=len(list(physics_options())),
                conditional_pairs=len(list(physics_options("conditional"))),
                same_digit_pairs=len(list(physics_options("same_digits"))),
                reverse_panels=len(list(reverse_checks())),finals=len(list(finals())),
                exams=len(list(fixed_exams())),including_tentative=len(list(fixed_exams(include_tentative=True))),
                approved_seats=None)


def progress_rows():
    yield dict(school_id="berkeley.edu",term="2026-fall",scenario_id="physics_constraints_and_finals",
               run_id="berkeley-physics-links-v1-20261226",evidence_type="real_partial",
               artifact_path="university/policies/BERKELEY_PHYSICS_LINKS.md",status="reference_only",
               blocker="conditional_lab_mapping_and_unpublished_rooms",coverage=summary())


if __name__ == "__main__":
    print(json.dumps(summary(),indent=2))
