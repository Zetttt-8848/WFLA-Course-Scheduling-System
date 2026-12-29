"""Clock-only sensitivity calculations. No student demand, booking or available-seat inference."""
from __future__ import annotations

from collections import Counter
from datetime import date, datetime

from .review import (NONE, build, build_groups, campus_time, event_slots,
                     overlap, require)
from .routing import labels, screen_route, writing_rules
from .supplement import CHECKED, supplemental
from .pilot import pilot_data, report_pilot


def observations(x, extra, dated, fixed):
    """Keep secondary publication clocks separate from the program's 145 bounded rows."""
    events = extra["extra_activity_evidence"]
    stamp = events["event_1"]["template_dates"]
    qa, qb = (datetime.strptime(s,"%Y%m%dT%H%M%S") for s in stamp.split("/"))
    require(qa.date() == qb.date() == date.fromisoformat(x["options"][0]["dates_only"][0]),
            "Signature date changed")
    day = qa.date().isoformat()
    a,b = [campus_time(day,v.strftime("%H:%M")) for v in (qa,qb)]
    theatre = x["options"][19]
    t_day,t_start,missing = theatre["clock_rows"][0]
    info = events["event_20"]
    require(missing is None and t_day == info["show_date"] and t_start == info["start"],
            "Separate theatre source needs review")
    start = campus_time(t_day,t_start)
    finish = start + info["runtime_minutes"]
    require(finish // 1440 == start // 1440, "Unexpected overnight show")
    pickup = start - theatre["suggested_lead_minutes"]
    drop = x["options"][24]
    drop_day,first,last = drop["clock_rows"][0]
    step,required=drop["flex"]
    drop_ranges=[(t,t+step*required) for t in range(campus_time(drop_day, first),
                                                  campus_time(drop_day, last)-step*required+1,step)]
    volunteer = [f for f in fixed if f[0] == 18]
    role_buffer = extra["teaching"]["typical_peer_lead_minutes"]
    event_rows = []
    retreat_day = date.fromisoformat(x["options"][13]["dates_only"][0]).toordinal()
    for i, records in dated.items():
        def collision(s,e):
            return any(overlap((s,e),r) for r in records)

        day_gaps = [a-end for begin,end in records if begin // 1440 == a // 1440 and end <= a]
        gate = records[x["labs"]["called"]-1][0]
        earlier = sum(end//1440 < gate//1440 and not collision(begin,end)
                      for _,_,begin,end in volunteer)
        same_day = sum(end//1440 == gate//1440 and end <= gate and not collision(begin,end)
                       for _,_,begin,end in volunteer)
        event_rows.append(dict(section=i,
            signature_clash_if_local=collision(a,b),
            gap_to_signature_if_same_day=min(day_gaps) if day_gaps else None,
            retreat_same_start_date=any(s//1440==retreat_day for s,_ in records),
            theatre_clash_if_venue_duration=collision(pickup,finish),
            drop_in_no_overlap=sum(not collision(s,e) for s,e in drop_ranges),
            volunteer_earlier_date=earlier,volunteer_same_day_ending_by_class=same_day,
            peer_buffer_increments=sum(
                not collision(s,e) and any(overlap((s,e),(u-role_buffer,v)) for u,v in records)
                for _,_,s,e in fixed)))
    gaps=[r["gap_to_signature_if_same_day"] for r in event_rows if r["gap_to_signature_if_same_day"] is not None]
    return dict(type="conditional_clock_screens",N=None,K=None,hard_violations=None,pass_95=None,
                signature_if_local=[qa.strftime("%H:%M"),qb.strftime("%H:%M")],
                signature_overlaps=sum(r["signature_clash_if_local"] for r in event_rows),
                signature_sameday=len(gaps),signature_shortest_gap=min(gaps),
                retreat_sameday_sections=sum(r["retreat_same_start_date"] for r in event_rows),
                theatre_venue_finish=f"{finish%1440//60:02}:{finish%60:02}",
                theatre_overlaps=sum(r["theatre_clash_if_venue_duration"] for r in event_rows),
                drop_in_starts=[f"{t%1440//60:02}:{t%60:02}" for t,_ in drop_ranges],
                drop_in_count=dict(sorted(Counter(r["drop_in_no_overlap"] for r in event_rows).items())),
                volunteer_earlier_day=sum(r["volunteer_earlier_date"] for r in event_rows),
                volunteer_same_day=sum(r["volunteer_same_day_ending_by_class"] for r in event_rows),
                peer_buffer_additional_overlaps=sum(r["peer_buffer_increments"]
                                                    for r in event_rows),
                by_section=event_rows)


def comparison(x, fixed, dated):
    """List raw clashes, including those affected by a heading discrepancy."""
    out=[]
    for section, sessions in dated.items():
        for topic, choice, a, b in fixed:
            for j,(start,end) in enumerate(sessions,1):
                if overlap((a,b),(start,end)):
                    out.append(dict(section=section, session=j, topic=topic, choice=choice,
                                    day=date.fromordinal(a//1440).isoformat(),
                                    minutes=min(end,b)-max(start,a)))
    return out


def assemble():
    base=build()
    x,extra=base["sources"],supplemental()
    require(extra["term"]==x["term"],"Different terms")
    meetings,dated=build_groups(x)
    _,fixed=event_slots(x)
    sensitivity=observations(x,extra,dated,fixed)
    conflicts=comparison(x,fixed,dated)
    require(len(conflicts)==base["timing"]["overlaps"],"Recheck listed overlaps")
    require(sensitivity["volunteer_earlier_day"]+sensitivity["volunteer_same_day"]==
            base["timing"]["predeadline_no_overlap"],"Deadline components")
    linked=labels(x)
    by_section = []
    for i,info in linked.items():
        dayset = [date.fromordinal(s//1440).isoformat() for s,_ in dated[i]]
        by_section.append(dict(section=i, **info, days=dayset, **meetings["due_by_section"][i],
                               **base["timing"]["section_screens"][i]))
    routes = {}
    for role,key in (("first_year_degree","02"),("degree_seeking_transfer",None),
                     ("formal_cooperative_transfer",None),
                     ("holy_cross_gateway_first_year","04")):
        routes[role]=screen_route(x,role,tag=key)
    return dict(base=base,extra=extra,extra_digest=CHECKED,sections=by_section,
                timing_variants=sensitivity,conflicts=conflicts,routes=routes,
                pilot=report_pilot(pilot_data()),
                writing=[writing_rules(extra,advanced_writing_credit=a) for a in (None,False,True)],
                **NONE)
