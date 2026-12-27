"""Evaluate fixed published events in local campus wall time."""

from __future__ import annotations

from datetime import date, timedelta
from itertools import combinations
import re

from ..relocations.review import require

DAYS = "MTWRFSU"


def minutes(value):
    require(re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", value), "Invalid wall clock")
    return int(value[:2]) * 60 + int(value[3:])


def span(value):
    a, b = value.split("-")
    start, end = minutes(a), minutes(b)
    require(start < end, "Non-positive duration")
    return start, end


def shared(a, b):
    return max(0, min(a[1], b[1]) - max(a[0], b[0]))


def meeting(row):
    if row[0] == "lec_online":
        require(row[3] == "ARRANGED" and row[2] == "n.a.", "Review online label")
        return ()
    require(row[0] != "external" and row[2] and set(row[2]) <= set(DAYS)
            and len(row[2]) == len(set(row[2])), "Invalid local meeting")
    return tuple((day, span(row[3])) for day in row[2])


def weekly_overlap(a, b):
    return sum(shared(x, y) for d, x in meeting(a) for f, y in meeting(b) if d == f)


def instruction_days(academic):
    first = date.fromisoformat(academic["start"])
    last = date.fromisoformat(academic["end"])
    lo, hi = map(date.fromisoformat, academic["break_dates"])
    skip = set(map(date.fromisoformat, academic["days_off"]))
    return [day for j in range((last - first).days + 1) if (day := first + timedelta(days=j))
            and day.weekday() < 5 and day not in skip and not lo <= day <= hi]


def fixed_event(label, calendar):
    day, clock = label.split()
    require(day in calendar["finals_weekdays"] and day != calendar["reading"], "Outside regular finals")
    when = date.fromisoformat(day)
    require(when.weekday() < 5, "Check weekend.")
    start, end = span(clock)
    require(end - start == 180, "Recheck final exam length")
    return when.toordinal() * 1440 + start, when.toordinal() * 1440 + end


def portfolio(events):
    """Separate strict windows from exact endpoints. Only fixed synchronous finals enter here."""
    for value in events.values():
        require(len(value) == 2 and all(type(t) is int for t in value) and value[1] > value[0],
                "Invalid fixed event")
    overlaps, inside, boundary = [], [], []
    for a, b in combinations(sorted(events), 2):
        overlap = shared(events[a], events[b])
        if overlap:
            overlaps.append([a, b, overlap])
    for trio in combinations(sorted(events), 3):
        starts = [events[t][0] for t in trio]
        distance = max(starts) - min(starts)
        if distance < 1440:
            inside.append(list(trio))
        elif distance == 1440:
            boundary.append(list(trio))
    return dict(overlap_minutes=overlaps, starts_under_24h=inside, starts_exactly_24h=boundary)


def quizzes(academic):
    days = instruction_days(academic)
    z = academic["cs124"]
    labels = list(map(date.fromisoformat, z["quiz_labels"]))
    require(len(labels) == z["published_count"] == len(set(labels)), "Check quiz count")
    require(all(d in days and DAYS[d.weekday()] in z["meeting_days"] for d in labels), "Closed quiz date")
    end_note = date.fromisoformat(z["unnumbered_final_week_tuesday"])
    last_tuesday = max(d for d in days if d.weekday() == 1)
    require(last_tuesday == end_note, "Review last-week syllabus reference")
    by_day = {}
    for periods in academic["cbtf_weekly"]["weekly_envelopes"].values():
        for pattern, clock in periods:
            a, b = span(clock)
            for day in pattern:
                by_day[day] = by_day.get(day, 0) + b - a
    weeks = {d.isocalendar()[:2] for d in labels}
    study = [d for d in days if DAYS[d.weekday()] in z["meeting_days"] and d.isocalendar()[:2] in weeks]
    require(len(weeks) == len(labels), "Duplicated weekly quiz")
    return dict(labels=len(labels), non_monday_labels=[d.isoformat() for d in labels if d.weekday()],
                printed_last=labels[-1].isoformat(), last_tuesday_reference=last_tuesday.isoformat(),
                discrepancy=last_tuesday != labels[-1],
                nominal_minutes_if_once_each=z["published_count"] * z["standard_minutes"],
                ordinary_week_site_minutes=by_day,
                weekday_candidates_in_label_weeks=len(study), actual_sittings=None,
                seat_capacity=None, staffed_openings=None)
