"""Independent check from the frozen lists, using calendar days and occupied minute sets.

No import of the section builder, interval sweep, conflict screen or routing rules.
"""
from __future__ import annotations

from collections import Counter
from datetime import date, time, timedelta
from itertools import combinations
from pathlib import Path

from ..relocations.review import NONE, digest, read, require


def minute(text):
    t = time.fromisoformat(text)
    require(t.isoformat(timespec="minutes") == text, "Expected complete local minutes")
    return 60*t.hour + t.minute


def known(x):
    """Expand the raw fixed rows. In this release 25 is a drop-in window."""
    for item in x["options"]:
        n = item["number"]
        for j, (day, begin, end) in enumerate(item["clock_rows"], 1):
            if n == 25 or not end:
                continue
            start, stop = minute(begin), minute(end)
            require(0 <= start < stop <= 1440, "Bad fixed event")
            yield (n, j, day, start, stop)


def after(week, day):
    return (date.fromisoformat(week) + timedelta(days=day)).isoformat()


def classes(x):
    """Make the class dates by advancing one calendar day, without the supplied week list."""
    days = {k:[] for k in "MTWRF"}
    tick = date(2026,8,24)
    while tick <= date(2026,11,13):
        if tick.weekday() < 5 and not date(2026,10,17) <= tick <= date(2026,10,25):
            days["MTWRF"[tick.weekday()]].append(tick.isoformat())
        tick += timedelta(days=1)
    require(days["M"] == x["week_starts"], "Weekly dates changed")
    for g in x["groups"]:
        for n,d,a,b in g["rows"]:
            require(len(days[d]) == 11 and minute(b)-minute(a)==75, "Incorrect class length")
            yield n,(d,a,b),tuple(days[d]),minute(a),minute(b)


def status_tally(x):
    owners = {n:g["tag"] for g in x["groups"] for n,*_ in g["rows"]}
    ids = {n:clock for n,clock,*_ in classes(x)}
    claims = {n:[g["tag"] for g in x["groups"] if g["heading"][0] <= n <= g["heading"][1]]
              for n in ids}
    disagreement = [dict(section=n,detail=t,heading=claims[n])
                    for n,t in owners.items() if claims[n] != [t]]
    grouped = []
    for g in x["groups"]:
        t=g["tag"]
        values = {i for i,owner in owners.items() if owner==t}
        named = {i for i,group in claims.items() if t in group}
        definite = {i for i in values & named if len(claims[i]) == 1}
        row = dict(tag=t,quad=g["quad"],members=len(g["members"]))
        for name,ids_in_group in (("detail",values),("heading",named),("unambiguous",definite)):
            row[name]=dict(sections=len(ids_in_group),distinct_clocks=len(set(ids[i] for i in ids_in_group)),
                           distinct_weekdays=len(set(ids[i][0] for i in ids_in_group)))
        grouped.append(row)
    return disagreement, grouped


def recompute(x, seats):
    entries = list(classes(x))
    require(len(entries) == len(set(e[0] for e in entries)) == 122, "Review section list")
    attendance = Counter()
    due = {}
    for section, (_, a, b), schedule, begin, end in entries:
        attendance.update((day,m) for day in schedule for m in range(begin,end))
        due[section] = dict(beloved=schedule[4], called=schedule[9], letter=after(schedule[10],7))
    require(sum(attendance.values()) == seats["minutes"], "Teaching minutes")
    peak = max(attendance.values())
    peak_intervals = sorted({slot for _,slot,dates,a,_ in entries
                             if any(attendance[day,a] == peak for day in dates)})
    mismatch, grouped = status_tally(x)
    observed = dict(details=len(entries),unique_clocks=len({v[1] for v in entries}),
                    meetings=sum(len(r[2]) for r in entries),minutes=sum(attendance.values()),
                    peak_concurrent=peak,peak_clocks=[list(p) for p in peak_intervals],
                    disputed=mismatch,neighborhoods=grouped,due_by_section=due)
    require(observed==seats,"Section, heading, attendance or deadline mismatch")
    return entries


def validate_events(x, recorded):
    rows, exceptions = [], []
    known_caps = Counter()
    for number, item in enumerate(x["options"],1):
        require(item["number"] == number, "Source order")
        slots = item["clock_rows"]
        require(len(slots) == len(set(tuple(slot) for slot in slots)), "Repeated time")
        if number in (1,14,21):
            require(not slots,"Review missing clocks")
            exceptions.append(dict(event=number,reason="dates_or_general_hours_only"))
        elif number==20:
            require(len(slots)==1 and slots[0][-1] is None, "Review missing end")
            exceptions.append(dict(event=number,reason="end_time_unspecified_by_program"))
        elif number==25:
            require(slots == [["2026-11-09","18:00","20:00"]] and item["flex"]==[20,3],
                    "RestFest window")
            exceptions.append(dict(event=number,reason="drop_in_window",possible_arrivals=4))
        if number in (1,13,18,21):
            subtotal = None
        elif item["basis"] == "single":
            subtotal = item["limit"]
        else:
            require(item["basis"] == "per_slot" and slots,"Unexpected position or cap")
            subtotal = sum(item["limit"] for _ in slots)
        if subtotal is not None:
            known_caps.update({item["unit"]:subtotal})
        late = [v for v in slots if number==3 and v[0] > "2026-09-29"]
        rows.append(dict(event=number,listed=len(slots),limit=item["limit"],basis=item["basis"],
                         population=item["unit"],nominal_subtotal=subtotal,after_heading=late))
    fixed=list(known(x))
    require(len(fixed)==145 and len(rows)==28, "Activity list changed")
    require(recorded==dict(details=rows,nominal_by_population=dict(known_caps),exceptions=exceptions,
                           bounded_fixed=len(fixed),listed_clocks=sum(r["listed"] for r in rows)),
            "Activity dates, limits or exception mismatch")
    return fixed


def _minutes(day,start,end):
    return frozenset((day,i) for i in range(start,end))


def repeat_screen(entries, fixed):
    """A second algorithm counts all choices, then removes intersecting and repeated pairs."""
    slots = [(_minutes(day,a,b),topic,day,a,b) for topic,_,day,a,b in fixed]
    indices = set(range(len(slots)))
    incompatible = {i:set() for i in indices}
    repeated = {i:set() for i in indices}
    for i,j in combinations(indices,2):
        k = slots[i]
        other = slots[j]
        if not k[0].isdisjoint(other[0]):
            incompatible[i].add(j)
            incompatible[j].add(i)
        elif k[1] == other[1]:
            repeated[i].add(j)
            repeated[j].add(i)

    def count_pairs(kept, allow_repeat=False):
        whole = len(kept)*(len(kept)-1)
        conflicts = sum(len(kept & incompatible[i]) for i in kept)
        repeats = 0 if allow_repeat else sum(len(kept & repeated[i]) for i in kept)
        return (whole - conflicts - repeats) // 2

    volunteer = {i for i in indices if slots[i][1] == 18}
    before = {i for i in indices if slots[i][2] < "2026-09-30"}
    discrepancy = {i for i in indices if slots[i][1] == 3 and slots[i][2] > "2026-09-29"}
    detail = {}
    for section,_,dates,start,end in entries:
        meetings = {(day,m) for day in dates for m in range(start,end)}
        free = {i for i in indices if meetings.isdisjoint(slots[i][0])}
        on_time = {i for i in volunteer if (slots[i][2],slots[i][4]) <= (dates[9],start)}
        walk = 0
        for i in on_time:
            _,_,day,a,b = slots[i]
            walk += ((day,b+20) <= (dates[9],start) and meetings.isdisjoint(_minutes(day,a-20,b+20)))
        detail[section] = dict(overlaps=len(indices-free),volunteer_overlaps=len(volunteer-free),
            volunteer_predeadline=len(on_time),volunteer_predeadline_no_overlap=len(on_time & free),
            volunteer_predeadline_walk_sensitivity=walk,
            distinct_topic_pairs=count_pairs(free),pairs_excluding_title_discrepancy=count_pairs(free-discrepancy),
            pairs_with_recommended_early_event=count_pairs(free)-count_pairs(free-before),
            pairs_allowing_topic_repeat=count_pairs(free, True))
    intervals = {k:[min(values),max(values)] for k in next(iter(detail.values()))
                 for values in ([c[k] for c in detail.values()],)}
    def total(key):
        return sum(v[key] for v in detail.values())
    n = len(entries)
    return dict(section_event_pairs=len(fixed)*n,overlaps=total("overlaps"),
                sections_with_any_overlap=sum(bool(r["overlaps"]) for r in detail.values()),
                volunteer_slots=len(volunteer),section_volunteer_pairs=n*len(volunteer),
                end_after_class_starts=n*len(volunteer)-total("volunteer_predeadline"),
                predeadline_with_overlap=total("volunteer_predeadline")-total("volunteer_predeadline_no_overlap"),
                predeadline_no_overlap=total("volunteer_predeadline_no_overlap"),
                predeadline_walk_sensitivity=total("volunteer_predeadline_walk_sensitivity"),
                early_slots=len(before),after_heading_slots=len(discrepancy),
                fixed_nonoverlap_pairs=count_pairs(indices,True),distinct_topic_fixed_pairs=count_pairs(indices),
                ranges=intervals,section_screens=detail)


def compare_every_minute(entries, fixed):
    """Produce the conflict table and endpoint sensitivity without timestamp arithmetic."""
    rows=[]
    check=[]
    occupied = [(topic,j,day,_minutes(day,a,b)) for topic,j,day,a,b in fixed]
    template = _minutes("2026-09-24",19*60,20*60)
    show = _minutes("2026-10-29",19*60,21*60)
    drop = [_minutes("2026-11-09",t,t+60) for t in (1080,1100,1120,1140)]
    for i,_,dates,a,b in entries:
        busy = {(day,m) for day in dates for m in range(a,b)}
        extra = {(day,m) for day in dates for m in range(a-10,a)}
        additions = 0
        for topic,j,day,block in occupied:
            n = len(block & busy)
            if n:
                rows.append(dict(section=i,session=1+dates.index(day),topic=topic,choice=j,
                                 day=day,minutes=n))
            elif extra & block:
                additions+=1
        good = [day for _,_,day,block in (r for r in occupied if r[0]==18)
                if not busy & block and max(block)<(dates[9],a)]
        check.append(dict(section=i,signature_clash_if_local=bool(template & busy),
                          gap_to_signature_if_same_day=(1140-b if "2026-09-24" in dates and b <= 1140 else None),
                          retreat_same_start_date="2026-10-02" in dates,
                          theatre_clash_if_venue_duration=bool(show & busy),
                          drop_in_no_overlap=sum(not busy & activity for activity in drop),
                          volunteer_earlier_date=len(good)-good.count(dates[9]),
                          volunteer_same_day_ending_by_class=good.count(dates[9]),
                          peer_buffer_increments=additions))
    return rows,check


def validate_sensitivity(variants, records):
    gaps = [e["gap_to_signature_if_same_day"] for e in records if e["gap_to_signature_if_same_day"] is not None]
    def tot(key):
        return sum(e[key] for e in records)
    require(variants==dict(type="conditional_clock_screens",N=None,K=None,hard_violations=None,pass_95=None,
             signature_if_local=["19:00","20:00"],signature_overlaps=tot("signature_clash_if_local"),
             signature_sameday=len(gaps),signature_shortest_gap=min(gaps),
             retreat_sameday_sections=tot("retreat_same_start_date"),
             theatre_venue_finish="21:00",theatre_overlaps=tot("theatre_clash_if_venue_duration"),
             drop_in_starts=["18:00","18:20","18:40","19:00"],
             drop_in_count=dict(Counter(e["drop_in_no_overlap"] for e in records)),
             volunteer_earlier_day=tot("volunteer_earlier_date"),
             volunteer_same_day=tot("volunteer_same_day_ending_by_class"),
             peer_buffer_additional_overlaps=tot("peer_buffer_increments"),by_section=records),
             "Clock sensitivity does not reproduce")


def validate_routes(base, routes):
    admission = dict(first_year_degree=dict(mor10101="required",senior_capstone="required_later"),
                     degree_seeking_transfer=dict(mor10101="exempt",senior_capstone="required"),
                     formal_cooperative_transfer=dict(mor10101="check_agreement",senior_capstone="check_agreement"),
                     holy_cross_gateway_first_year=dict(mor10101="check_partner_and_south",
                                                        senior_capstone="review_at_transfer"),
                     unresolved=dict(mor10101="review",senior_capstone="review"))
    require(base["admissions"]==admission,"Admission rules changed")
    templates = {"first_year_degree":("02","clock_candidates_only"),
                 "degree_seeking_transfer":(None,"transfer_exemption"),
                 "formal_cooperative_transfer":(None,"check_cooperative_agreement"),
                 "holy_cross_gateway_first_year":("04","partner_confirmation_needed")}
    require(set(routes)==set(templates),
            "Review admission classes")
    for role,r in routes.items():
        require(r["admission"]==admission[role] and (r["tag"],r["screening"])==templates[role]
                and r["listed_neighborhood"] is None and r["dates_supplied"]==r["gap_minutes"]==0,
                "Check class, neighborhood, dates or buffer")
        require(r["available_seats"] is None and r["booking"] is None and r["final_eligibility"] is None,
                "An advising check cannot authorize a registration")
        if role in ("degree_seeking_transfer","formal_cooperative_transfer"):
            require(not any(r[k] for k in ("agreed_candidates","disputed_candidates","outside","blocked")),
                    "Transfer rule changed")
            continue
        ids,questionable = ((set(range(23,35)),{20,21,22}) if role=="first_year_degree" else
                            (set(range(71,94)),{69,70}))
        require(not r["blocked"] and set(r["agreed_candidates"])==ids and set(r["disputed_candidates"])==questionable
                and set(r["outside"])==set(range(1,123))-ids-questionable
                and sum(len(r[k]) for k in ("agreed_candidates","disputed_candidates","outside"))==122,
                "Route lost a section or resolved a disputed ID")
        if role=="holy_cross_gateway_first_year":
            require(r["screening"]=="partner_confirmation_needed","Partner condition changed")


def validate_pilot(pilot, check):
    """Look up row positions by both keys. No automatic merge when either key is reused."""
    raw = pilot["rows"]
    rows = []
    for number,(section,crn,key) in enumerate(raw,1):
        section_rows = [s for s in raw if s[0] == section]
        crn_rows = [s for s in raw if s[1] == crn]
        rows.append(dict(position=number,section=section,crn=crn,rule=key,
                         group=("college" if number <= 8 else "program" if number <= 13
                                else "residence" if number <= 15 else "topical"),
                         restriction=number not in (4,5,16,17),
                         intended="engineering" if number in (4,5) else None,
                         repeated_section=len(section_rows)>1,repeated_crn=len(crn_rows)>1,
                         available_seats=None,meets=None))
    require(check==dict(term="Spring 2027",course="MOR 40101",credits=1,
                        participation="voluntary_pilot",sections_announced=20,
                        displayed=17,grouped_rows=dict(college=8,program=5,residence=2,topical=2),
                        unique_sections=16,unique_crns=16,disputed_positions=[9,13,14,17],
                        restricted=13,rows=rows,digest=digest(pilot),
                        N=None,K=None,hard_violations=None,pass_95=None),"Check cohort pilot")
    require([r["section"] for r in rows if r["repeated_section"]]==["18","18"]
            and [r["crn"] for r in rows if r["repeated_crn"]]==["39489","39489"]
            and pilot["individual_capstone_term"] is None,"Check repeated identifiers")


def verify(result):
    p = Path(__file__).resolve().parent
    x,extra=read(p/"facts.json"),read(p/"clarifications.json")
    base = result["base"]
    require(result["extra"]==extra and digest(extra)==result["extra_digest"]
            and base["sources"]==x and digest(x)==base["digest"]==extra["substrate"],
            "Evidence identity mismatch")
    for level in (result,base,extra,result["timing_variants"]):
        for field in ("N","K","hard_violations","pass_95"):
            require(field in level and level[field] is None,"Unsupported acceptance claim")
    require(all(base[k] is None and result[k] is None for k in NONE)
            and base["validated_assignments"] is None and base["available_seats"] is None
            and base["holdout_eligible"] is False and base["evidence_type"]=="real_partial"
            and base["status"]=="reference_only","Unsupported status")
    classes_out = recompute(x, base["sections"])
    fixed = validate_events(x,base["events"])
    timing=repeat_screen(classes_out,fixed)
    require(base["timing"]==timing,"Clock pairs, dates or section counts changed")
    table=[]
    for section,(d,start,end),days,_,_ in classes_out:
        owner,=[g["tag"] for g in x["groups"] if section in {r[0] for r in g["rows"]}]
        claims=[g["tag"] for g in x["groups"] if section in range(g["heading"][0],g["heading"][1]+1)]
        table.append(dict(section=section,detail=owner,heading=claims,weekday=d,start=start,end=end,
                          agreed=claims==[owner],days=list(days),
                          **base["sections"]["due_by_section"][section],**timing["section_screens"][section]))
    require(result["sections"]==table,"Exported section differs from source")
    rows,checks=compare_every_minute(classes_out, fixed)
    require(rows==result["conflicts"],"Conflict count correct but wrong contact minute or pair")
    validate_sensitivity(result["timing_variants"],checks)
    validate_pilot(read(p/"pilot.json"),result["pilot"])
    validate_routes(base,result["routes"])
    cases = {}
    for key,times,units,evidence in (("retreat",2,3,"independent"), ("volunteer",3,3,"volunteer"),
                                      ("associated",3,3,"associated_assignment"), ("conflict",1,2,"independent")):
        cases[key]=dict(participations=times,event_units=units,remaining_units=3-units,
                        signature="attended" if key!="conflict" else "check_conflict",called_path=evidence,
                        beloved_path="independent",final_credit=None)
    require(cases==base["conditional_examples"],"Conditional event credits changed")
    context=dict(usem_year=1,possible_shared_areas=extra["academic_context"]["usem_possible_other_core"],
                 timetable=None)
    ordinary=dict(one_of=["WR 13100","WR 13200","WR 13300","WR 13500"],first_year_required=True,
                  dated_outside_minutes=None,wr13200_off_campus_hours=[10,12])
    advanced=dict(attribute="WRIT",first_year_required=False)
    require(result["writing"]==[
                dict(**context,accepted_advanced_writing_credit=None,second=None,known_order=None),
                dict(**context,accepted_advanced_writing_credit=False,second=ordinary,known_order="either_order"),
                dict(**context,accepted_advanced_writing_credit=True,second=advanced,known_order=None)],
            "Writing option changed")
    return dict(sections=len(classes_out),events=len(fixed),pairs=len(classes_out)*len(fixed),
                overlaps=len(rows),occupied_minutes=sum(r["minutes"] for r in rows),pass_95=None)
