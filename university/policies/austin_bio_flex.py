"""P99. UT BIO 311C linked lecture attendance choices, not new registration rights."""
from __future__ import annotations

from collections import Counter
from datetime import date
import json

from . import DAYS, austin, austin_revisions

ROOT = austin_revisions.ROOT
FILE = "1acd069ad3daab9ee3fff5b0676f338a4a820d8f8c8cfa12a07f4ba55f69aa5c"
# Registration to home lecture from P82; term file p.2 gives the three class clocks.
GROUPS = {
    "11:00": ("17384941", "12:00", ("51545", "51550", "51555", "51560", "51565", "51570")),
    "12:00": ("17807389", "13:00", ("51595", "51600", "51605", "51610", "51615", "51620")),
    "14:00": ("17807404", "15:00", ("51685", "51690", "51695", "51700", "51705", "51710")),
}
HOME = {u: clock for clock, (_, _, group) in GROUPS.items() for u in group}
MIDTERMS = frozenset(("2026-09-14", "2026-10-12", "2026-11-09"))
FINAL = {
    "11:00": ("2026-12-11", "08:00", "10:00"),
    "12:00": ("2026-12-12", "15:30", "17:30"),
    "14:00": ("2026-12-11", "15:30", "17:30"),
}


def finals():
    for home, (day, start, end) in FINAL.items():
        doc, _, group = GROUPS[home]
        yield dict(course="BIO 311C", numbers=list(group), date=day,
                   days=DAYS[date.fromisoformat(day).weekday()], start=start, end=end,
                   source=ROOT+doc+"/", page=3, room=None, kind="syllabus", uniform_authorization=None)


def verify(rows, docs):
    by_id = {r["unique"]: r for r in rows}
    links = {r["unique"]: r for r in docs}
    labels = set()
    for u, clock in HOME.items():
        doc, end, _ = GROUPS[clock]
        rec = by_id.get(u)
        link = links.get(u)
        if (not rec or not link or rec["course"] != "BIO 311C" or link["course"] != "BIO 311C"
                or link["url"] != ROOT+doc+"/" or link["term"] != "2026-fall"):
            raise ValueError("Check BIO number and syllabus URL")
        m, d = rec["meetings"]
        if ((m["days"], m["start"], m["end"], m["building"], m["room"])
                != ("MWF", clock, end, "GSB", "2.124")
                or m["dates"] != austin.regular_dates("MWF") or d["index"] != 2
                or not m["teachers"] or len(m["teachers"]) != 1):
            raise ValueError("Changed BIO class")
        labels.add(tuple(m["teachers"]))
    if len(labels) != 1:
        raise ValueError("Check printed staff labels")
    return True


def registration(u):
    """One registration retains a fixed home, discussion, midterms and final."""
    home = HOME[u]
    doc, _, _ = GROUPS[home]
    return dict(course="BIO 311C", unique=u, home=home, source=ROOT+doc+"/", pages=[2, 3],
                discussion_component=2, discussion_attendance_required=False,
                discussion_transfer=None, registration_substitution=None,
                midterms=sorted(MIDTERMS), reported_friday_quizzes=10, quiz_dates=None,
                final=next(e for e in finals() if u in e["numbers"]), available=None)


def choices(u):
    """Date-by-date attendance possibilities. Never replace the registration record."""
    home = HOME[u]
    for day in austin.regular_dates("MWF"):
        for clock, (_, end, _) in GROUPS.items():
            if day in MIDTERMS and clock != home:
                continue
            yield dict(unique=u, date=day, start=clock, end=end, home=home, shifted=clock != home,
                       midterm=day in MIDTERMS, possible_quiz=date.fromisoformat(day).weekday() == 4,
                       target=(day, "GSB", "2.124", clock), available=None, registration_override=None)


def screen(u, blockers):
    """Inspect one candidate's lecture options against already expanded, known-time events.

    Supply only OTHER events, including the selected discussion if desired.
    Unknown components must be retained in the caller's uncertainty ledger.
    """
    busy = {}
    for b in blockers:
        if not (b.get("date") and b.get("start") and b.get("end") and b["start"] < b["end"]):
            raise ValueError("Resolve incomplete intervals outside this clock-only check")
        busy.setdefault(b["date"], []).append(b)
    for e in choices(u):
        clash = [b for b in busy.get(e["date"], ())
                 if max(e["start"], b["start"]) < min(e["end"], b["end"])]
        yield dict(e, clock_clear=not clash, overlapping_events=len(clash))


def daily_load_delta(plans):
    """Aggregate deviations from home clocks. One proposal per anonymous enrollment.

    Plans are (registration_number, {date: target_clock}). Only changes are needed.
    A negative number is not a guaranteed vacant seat. Day totals are conserved.
    """
    counts = Counter()
    days = frozenset(austin.regular_dates("MWF"))
    for u, shifts in plans:
        home = HOME[u]
        for day, clock in shifts.items():
            if day not in days or clock not in GROUPS or (day in MIDTERMS and clock != home):
                raise ValueError("Attendance choice outside the stated options")
            counts[day, home] -= 1
            counts[day, clock] += 1
    for (day, clock), n in sorted(counts.items()):
        if n:
            yield dict(date=day, start=clock, end=GROUPS[clock][1], delta=n,
                       building="GSB", room="2.124", actual_load=None, remaining_capacity=None)


def summary():
    return dict(registered_numbers=len(HOME), distinct_lectures=len(GROUPS), nominal_mwf_dates=42,
                fixed_midterm_dates=len(MIDTERMS), finals=len(FINAL), weekly_room="GSB 2.124",
                same_original_staff_label=True, reported_friday_quizzes=10,
                authorized_registration_transfer=None, lecture_remaining_seats=None)


def progress_rows():
    yield dict(school_id="utexas.edu", term="2026-fall", scenario_id="ut_bio_lecture_choices",
               run_id="austin-bio-flex-p99-20261226", evidence_type="real_partial",
               artifact_path="university/policies/AUSTIN_BIO_FLEX.md", status="reference_only",
               blocker="registration_waiver_not_established_lecture_stock_and_friday_dates_unknown",
               coverage=summary())


if __name__ == "__main__":
    print(json.dumps(summary(), indent=2))
