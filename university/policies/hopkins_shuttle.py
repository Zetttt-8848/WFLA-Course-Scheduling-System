"""Fall 2026 example of schedule-dependent, directional campus travel checks."""
from datetime import date
from itertools import product
import json
import re
from . import travel

SOURCE = "https://jhfre.jhu.edu/wp-content/uploads/UPDATED-Fall-2026-Homewood-Peabody-JHMI-Schedule.pdf#page=2"
SERVICE = "https://jhfre.jhu.edu/ts/transportation/shuttle-services/"
NO_SERVICE = {"2026-09-07", "2026-11-26", "2026-12-25", "2027-01-01"}

# Deliberately a subset: Mon-Fri southbound from stop 8 (Interfaith Center)
# to stop 13 (Peabody Institute), omitting the 11 AM - noon ambiguity and nights.
# Within the second window the schedule alternates 7 and 8 minutes after 16:00.
MORNING = (*range(450,571,6), *range(580,661,10))
AFTERNOON = (*range(720,961,10), *(t for k in range(960,1080,15) for t in (k+7,k+15)))


def _minute(value):
    if not isinstance(value,str) or not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d",value):
        raise ValueError("Expected a local HH:MM value")
    return int(value[:2])*60 + int(value[3:])


def _clock(minute):
    return f"{minute//60:02}:{minute%60:02}"


def handoff(day, finish, begin, *, to_stop, from_stop):
    """Both walk/boarding margins are explicit scenario assumptions in minutes.

    The PDF times are no-earlier-than times. A departure can be later, and
    a typical travel interval is neither a hard lower nor upper bound.
    """
    stamp = date.fromisoformat(day)
    if any(type(t) is not int or t<0 for t in (to_stop,from_stop)):
        raise ValueError("Both walk and boarding margins must be nonnegative minutes")
    ends, begins = _minute(finish), _minute(begin)
    if begins < ends:
        raise ValueError("Check overlapping or overnight courses separately")
    estimate, = [r for r in travel.routes() if r["school_id"]=="jhu.edu" and
                 (r["origin"],r["destination"],r["mode"])==("Homewood","Peabody","shuttle")]
    ready = ends+to_stop
    info = dict(school_id="jhu.edu", term="2026-fall", date=day,
                origin="Interfaith Center", destination="Peabody Institute", stop_numbers=[8,13],
                source=SOURCE, retrieved="2026-12-26", estimate_source=estimate["url"],
                lesson_end=finish,next_start=begin, gap_minutes=begins-ends, to_stop=to_stop,from_stop=from_stop,
                departure=None, slack_minutes=None, verified_feasibility=None)
    if day in NO_SERVICE:
        return dict(info,status="no_service")
    if not "2026-08-31" <= day <= "2026-12-19" or stamp.weekday()>4:
        return dict(info,status="outside_subset")
    active = next((window for window in (MORNING,AFTERNOON) if window[0]<=ready<=window[-1]),None)
    if not active:
        return dict(info,status="outside_subset")
    dep = next(t for t in active if t>=ready)
    budget = begins-dep-from_stop
    info.update(departure=_clock(dep), scheduled_wait_minutes=dep-ready,
                ride_range_minutes=[estimate["low"],estimate["high"]],
                slack_minutes=[budget-estimate["high"],budget-estimate["low"]])
    status = "below_typical" if budget<estimate["low"] else (
             "within_typical" if budget<estimate["high"] else "covers_typical")
    return dict(info,status=status)


def review(left, right, *, to_stop, from_stop):
    """Compare two selected sections. Reverse travel, all other courses and exceptions remain unchecked."""
    if any(r["school_id"]!="jhu.edu" or r["term"]!="2026-fall" or r.get("known_canceled")
           for r in (left,right)):
        raise ValueError("Check term or cancellation")
    if (left["location"],right["location"])!=("Homewood Campus","Peabody"):
        raise ValueError("This sample covers only Homewood to Peabody")
    for i,j in product(range(len(left["intervals"])),range(len(right["intervals"]))):
        a,b = left["intervals"][i], right["intervals"][j]
        if not a["calendar_dates"] or not b["calendar_dates"]:
            yield dict(status="unresolved_dates",left=i+1,right=j+1,verified_feasibility=None)
            continue
        if a["end"]>b["start"]:
            continue
        for day in sorted(set(a["calendar_dates"]).intersection(b["calendar_dates"])):
            yield dict(handoff(day,a["end"],b["start"],to_stop=to_stop,from_stop=from_stop),left=i+1,right=j+1)


def progress_rows():
    yield dict(school_id="jhu.edu",term="2026-fall",scenario_id="jhmi_southbound_windows",
               run_id="jhu-shuttle-v1-20261226",evidence_type="real_partial",status="reference_only",
               blocker="limited_southbound_schedule_no_actual_travel_time_or_room_locations",
               coverage=dict(departures=len(MORNING)+len(AFTERNOON),directions=1,service_windows=2),
               artifact_path="university/policies/HOPKINS_SHUTTLE.md")


if __name__ == "__main__":
    print(json.dumps(handoff("2026-09-08","09:50","10:15",to_stop=5,from_stop=5),indent=2))
