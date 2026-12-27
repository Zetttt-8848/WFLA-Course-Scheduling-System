"""P95. UT Austin UGS dated alternatives, displaced regular meetings and additional events."""
from __future__ import annotations

from collections import Counter
from copy import deepcopy
import json

from . import austin_cs312, austin_revisions

ROOT = austin_revisions.ROOT
SERIES = "https://undergraduates.utexas.edu/first-year-experience/herbert-family-university-lecture-series"
VENUES = "https://universityunions.utexas.edu/reserve/event-spaces"
FACTS = "https://studentlife.utexas.edu/so/find-a-space.php"
TUE = "2026-09-29"
WED = "2026-09-30"
WEEKEND = ("67980", "67985")
# Numbers, syllabus, pages, attendance interpretation, dates. No automatic rule for every UGS.
RULES = (
    (("67305",), "17388612", (3, 6), "choose_one", (TUE, WED)),
    (("67370",), "17373781", (3,), "choose_one", (TUE, WED)),
    (("67430",), "17388639", (5,), "choose_one", (TUE, WED)),
    (("67545",), "17401597", (2,), "choose_one", (TUE, WED)),
    (("67605",), "17384310", (2, 6), "replace_class_choose_one", (TUE,)),
    (("67650",), "17382740", (11,), "choose_one", (TUE, WED)),
    (("67655",), "17404674", (7,), "choose_one", (TUE, WED)),
    (WEEKEND, "17369068", (2, 5), "choose_one", (TUE, WED)),
    (("68635", "68640", "68645"), "17413167", (2, 7, 8), "at_least_one", (TUE, WED)),
    (("68985", "68990", "68995"), "17401374", (3, 7), "at_least_one", (TUE, WED)),
    (("69010", "69015", "69020"), "17375543", (8,), "at_least_one", (TUE, WED)),
)
# These are not additional in-person requirements in options().
REVIEW = (
    (("67315",), "17373493", (1, 5), "title_number_66740_disagrees"),
    (("67565",), "17724607", (2,), "attendance_required_count_unspecified"),
    (("67635",), "17373353", (2, 3, 7), "conflicting_september_dates"),
    (("68715", "68720", "68725", "68730", "68735", "68740", "68745", "68750"),
     "17363072", (4, 7), "video_allowed"),
    (("69145", "69150", "69155", "69160", "69165", "69170"),
     "17402475", (5,), "among_other_event_choices"),
)


def series():
    """Four shared event windows. No reservation or capacity per section."""
    for day in (TUE, WED):
        for start, end in (("17:30", "18:30"), ("19:30", "20:30")):
            yield dict(event=f"HMA-{day}-{start}", date=day, start=start, end=end, building="HMA",
                       room=None, series_sources=[ROOT+"17413167/", ROOT+"17375543/"],
                       pages=[[7, 8], [8]], available=None, allocation=None)


def venue():
    return dict(building="HMA", venue="Hogg Memorial Auditorium", listed_capacity=1007,
                source=VENUES, alternate_capacity=1000, fixed_seat_counts=[634, 363],
                alternate_source=FACTS, event_limit=None, reserved_for_courses=None)


def requirements():
    for ids, doc, pages, rule, days in RULES:
        for u in ids:
            yield dict(unique=u, rule=rule, source=ROOT+doc+"/", pages=list(pages), minimum=1,
                       options=[e["event"] for e in series() if e["date"] in days],
                       attendance_verified=None)


def review():
    for ids, doc, pages, reason in REVIEW:
        for u in ids:
            yield dict(unique=u, reason=reason, source=ROOT+doc+"/", pages=list(pages))


def extra_events():
    """Both blocks required by the UGS 303 special weekend. Locations not assigned here."""
    for day, start, end in (("2026-09-25", "17:00", "21:00"), ("2026-09-26", "08:30", "18:00")):
        yield dict(event="weekend-"+day, date=day, start=start, end=end, numbers=list(WEEKEND),
                   source=ROOT+"17369068/", pages=[1, 4, 9], building=None, room=None, seats=None)


def displaced():
    yield dict(unique="67605", index=1, date=TUE, source=ROOT+"17384310/", pages=[2, 6],
               printed=("TR", "12:30", "14:00"))
    for u, start, end in (("67980", "09:00", "10:00"), ("67985", "10:00", "11:00")):
        yield dict(unique=u, index=2, date="2026-09-25", source=ROOT+"17369068/", pages=[4, 9],
                   printed=("F", start, end))


def overlay(rows):
    """Remove only verified regular occurrences. Model requirements and extra_events separately."""
    edits = {e["unique"]: e for e in displaced()}
    result = []
    for row in rows:
        rule = edits.get(row["unique"])
        if not rule:
            result.append(row)
            continue
        r = deepcopy(row)
        m = r["meetings"][rule["index"]-1]
        if ((m["days"], m["start"], m["end"]) != rule["printed"] or m["index"] != rule["index"]
                or r["course"] != ("UGS 302" if rule["unique"] == "67605" else "UGS 303")):
            raise ValueError("Recheck the regular component")
        for field in ("dates", "candidate_dates"):
            if field in m:
                if not m[field] or rule["date"] not in m[field]:
                    raise ValueError("Occurrence changed or already removed")
                m[field] = [dt for dt in m[field] if dt != rule["date"]]
        m["exception_details"] = rule
        result.append(r)
    return result


def _relation(event, start, end):
    if max(event["start"], start) < min(event["end"], end):
        return "overlap"
    if event["end"] == start or event["start"] == end:
        return "adjacent"
    return None


def screen(rows):
    """For one proposed basket. No travel, attendance, capacity or registration claims."""
    rows = overlay(rows)
    ids = {r["unique"] for r in rows}
    events = {e["event"]: e for e in series()}
    for rule in requirements():
        if rule["unique"] not in ids:
            continue
        for event_id in rule["options"]:
            e = events[event_id]
            flags = []
            for r in rows:
                for m in r["meetings"]:
                    days = m.get("candidate_dates", m.get("dates"))
                    if not days or e["date"] not in days or not m["start"] or not m["end"]:
                        continue
                    kind = _relation(e, m["start"], m["end"])
                    if kind:
                        flags.append(dict(registered=r["unique"], component=m["index"], relation=kind))
            for cs in austin_cs312.exams():
                if cs["date"] != e["date"] or not ids.intersection(cs["listed_numbers"]):
                    continue
                kind = _relation(e, cs["start"], cs["end"])
                if kind:
                    flags.append(dict(registered=sorted(ids.intersection(cs["listed_numbers"])),
                                      component="cs_exam", relation=kind))
            yield dict(**e, unique=rule["unique"], flags=flags,
                       blocked_by_clock=any(f["relation"] == "overlap" for f in flags),
                       travel_checked=False)


def verify(rows, docs):
    rows = list(rows)
    printed = {r["unique"] for r in rows}
    links = {r["unique"]: r for r in docs}
    for rule in (*requirements(), *review()):
        u = rule["unique"]
        if (u not in printed or u not in links or links[u]["url"] != rule["source"]
                or links[u]["term"] != "2026-fall" or links[u]["course"] not in ("UGS 302", "UGS 303")):
            raise ValueError("Check syllabus and print links")
    overlay(rows)
    return True


def summary():
    items = list(requirements())
    return dict(numbers=len(items), rules=dict(Counter(r["rule"] for r in items)),
                review_numbers=len(list(review())), shared_series_events=len(list(series())),
                displaced_regular_occurrences=len(list(displaced())), additional_weekend_blocks=2,
                verified_seat_stock=None, permitted_makeup=None)


def progress_rows():
    yield dict(school_id="utexas.edu", term="2026-fall", scenario_id="ut_signature_event_windows",
               run_id="austin-events-p95-20261226", evidence_type="real_partial",
               artifact_path="university/policies/AUSTIN_EVENTS.md", status="reference_only",
               blocker="alternative_sessions_no_allocated_seats_travel_or_full_coverage", coverage=summary())


if __name__ == "__main__":
    print(json.dumps(summary(), indent=2))
