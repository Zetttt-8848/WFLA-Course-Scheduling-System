"""P85. UT Austin CH 104M/N two-room alternation with explicit holiday sensitivity."""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
import re

from . import austin, austin_print

SOURCE = austin.PDF
COURSES = ("CH 104M", "CH 104N")
BASES = ("calendar_week", "meeting_index")
# Observed P82 topic groups (not sections). All numbers in one group have the
# same two WEL locations. This is a transcription of locations, not a guess
# based on the nearest consecutive section number.
LOCATION_RANGES = (
    (5827, 5831, "2.110", "5.130"),
    (5832, 5836, "2.110", "5.132"),
    (5837, 5840, "2.110", "5.134"),
    (5841, 5844, "2.110", "5.136"),
    (5845, 5848, "2.110", "5.146"),
    (5849, 5849, "3.134", "5.140"),
)
ROOMS = {g: (a, b) for lo, hi, a, b in LOCATION_RANGES for g in range(lo, hi+1)}


def verify_notes(doc):
    """Verify locations and weekly/initial-room rules from an authorized P82 document."""
    counts = Counter()
    for record in austin_print._groups(doc):
        if record["course"] not in COURSES:
            continue
        text = record["note"]
        rooms = re.findall(r"\bWEL ([0-9]\.[0-9]{3})\b", text)
        if (tuple(rooms) != ROOMS.get(record["group"])
                or "location will alternate week to week" not in text
                or "posted assigned room your first class day" not in text):
            raise ValueError("Re-check room rotation source")
        counts[record["course"]] += 1
    if counts != {"CH 104M": 150, "CH 104N": 30}:
        raise ValueError("Rotation note coverage changed")
    return dict(counts)


def _index(rows):
    groups = defaultdict(dict)
    numbers = set()
    totals = Counter()
    for r in rows:
        course = r["course"]
        if course not in COURSES:
            continue
        u = r["unique"]
        if u in numbers or len(r["meetings"]) != 1:
            raise ValueError("Duplicate or unexpected chemistry component")
        numbers.add(u)
        totals[course] += 1
        m = r["meetings"][0]
        loc = ROOMS.get(r["group"])
        if (not loc or m["building"] != "WEL" or m["room"] not in loc
                or (course == "CH 104N") != (loc[0] == "3.134")
                or m["days"] not in ("T", "W", "R", "F") or m["dates"] != austin.regular_dates(m["days"])
                or r["special_pattern"]):
            raise ValueError("Location or date differs from print edition")
        key = course, m["days"], m["start"], m["end"], loc
        if m["room"] in groups[key]:
            raise ValueError("Ambiguous initial location")
        groups[key][m["room"]] = r
    if totals != {"CH 104M": 150, "CH 104N": 30} or any(len(pair) != 2 for pair in groups.values()):
        raise ValueError("Supply the complete two-course projection before filtering")
    return groups


def pairs(rows):
    """Evidence-based complementary locations, NOT required student co-enrollment."""
    for (course, days, start, end, (a, b)), pair in sorted(_index(rows).items()):
        yield dict(course=course, days=days, start=start, end=end, building="WEL", rooms=[a, b],
                   first=pair[a]["unique"], second=pair[b]["unique"],
                   first_group=pair[a]["group"], second_group=pair[b]["group"],
                   first_page=pair[a]["page"], second_page=pair[b]["page"],
                   first_meets_with=pair[a]["meets_with"], second_meets_with=pair[b]["meets_with"],
                   shared_capacity=None, joint_registration=None)


def expand(rows, *, basis):
    """Replace only these chemistry rows with dated candidates; no extra seats or teachers."""
    if basis not in BASES:
        raise ValueError(f"Choose one of {BASES}")
    for (course, _, _, _, (a, b)), pair in sorted(_index(rows).items()):
        for initial, other in ((a, b), (b, a)):
            r = pair[initial]
            m = r["meetings"][0]
            dates = m["dates"]
            anchor = date.fromisoformat(dates[0])
            for i, day in enumerate(dates):
                delta = (date.fromisoformat(day) - anchor).days
                if delta % 7:
                    raise ValueError("A weekday shift needs manual review")
                week = delta // 7
                flip = (week if basis == "calendar_week" else i) % 2
                yield dict(m, unique=r["unique"], course=course, date=day, room=other if flip else initial,
                           first_room=initial, alternate_room=other, partner=pair[other]["unique"],
                           basis=basis, assumed_first=dates[0], occurrence=i+1, week=week+1,
                           room_confirmed_for_date=None)


def statistics(rows):
    data = list(rows)
    links = list(pairs(data))
    calendar = list(expand(data, basis="calendar_week"))
    compare = {(m["unique"], m["date"]): m["room"] for m in expand(data, basis="meeting_index")}
    counts = Counter((m["date"], m["start"], m["room"]) for m in calendar)
    differences = [m for m in calendar if m["room"] != compare[m["unique"], m["date"]]]
    return dict(verified_numbers=2*len(links), complementary_pairs=len(links),
                pairs_by_course=dict(Counter(p["course"] for p in links)),
                possible_meetings=len(calendar), different_rooms=len(differences),
                differing_dates=sorted({m["date"] for m in differences}),
                simultaneous_groups_wel_2110=sum(k[-1] == "2.110" and v > 1 for k, v in counts.items()),
                max_concurrent_registrations=max(counts.values()),
                verified_joint_inventory=None, confirmed_holiday_phase=None)


def summary():
    return dict(verified_numbers=180, complementary_pairs=90, pairs_by_course={"CH 104M": 75, "CH 104N": 15},
                possible_meetings=2520, different_rooms=180,
                differing_dates=["2026-12-01", "2026-12-02", "2026-12-03", "2026-12-04"],
                simultaneous_groups_wel_2110=210, max_concurrent_registrations=5,
                verified_joint_inventory=None, confirmed_holiday_phase=None)


def progress_rows():
    yield dict(school_id="utexas.edu", term="2026-fall", scenario_id="ut_chem_weekly_rooms",
               run_id="austin-rotation-p85-20261226", evidence_type="real_partial",
               artifact_path="university/policies/AUSTIN_ROTATION.md", status="reference_only",
               blocker="holiday_alternation_and_combined_enrollment_ceiling_unconfirmed", coverage=summary())


if __name__ == "__main__":
    import argparse
    import json
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", type=Path)
    parser.add_argument("--projection", type=Path)
    args = parser.parse_args()
    if args.pdf:
        with austin_print.open_print(args.pdf) as document:
            verify_notes(document)
    result = statistics(austin.sections(args.projection)) if args.projection else summary()
    if result != summary():
        raise ValueError("Rotation projection changed")
    print(json.dumps(result, indent=2))
