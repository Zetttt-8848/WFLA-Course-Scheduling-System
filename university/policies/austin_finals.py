"""P92. Austin Fall 2026 registrar final-exam templates and section syllabus evidence."""
from __future__ import annotations

from collections import Counter
from datetime import date, datetime
from itertools import combinations
import json

from . import DAYS, austin_cs312, austin_revisions

SOURCE = "https://registrar.utexas.edu/schedules/269/finals"
ROOT = austin_revisions.ROOT
# Regular cases on the Office of the Registrar chart, campus local time.
DEFAULT = {
    "MWF": (("08:00", 14, "13:00"), ("09:00", 14, "10:30"), ("10:00", 10, "15:30"),
            ("11:00", 11, "08:00"), ("12:00", 12, "15:30"), ("13:00", 11, "13:00"),
            ("14:00", 11, "15:30"), ("15:00", 12, "19:00"), ("16:00", 11, "19:00"),
            ("17:00", 11, "19:00")),
    "TR": (("08:00", 11, "10:30"), ("09:30", 14, "08:00"), ("11:00", 10, "13:00"),
           ("12:30", 10, "08:00"), ("14:00", 12, "08:00"), ("15:30", 12, "13:00"),
           ("17:00", 10, "19:00")),
}
EVENING = {"M": (14, "19:00"), "T": (14, "15:30"), "W": (12, "19:00"),
           "R": (10, "19:00"), "F": (11, "19:00")}
UNIFORM = {
    10: ("08:00", "12:00", "15:30", "19:00"),
    11: ("15:30", "19:00"),
    12: ("08:00", "12:00", "15:30", "19:00"),
    14: ("15:30", "19:00"),
}


def _minutes(value):
    v = datetime.strptime(value, "%H:%M")
    if v.strftime("%H:%M") != value:
        raise ValueError("Use zero-padded HH:MM")
    return 60*v.hour + v.minute


def _slot(day, clock, kind):
    dt = date(2026, 12, day)
    duration = 3 if kind == "uniform" else 2
    return dict(date=str(dt), days=DAYS[dt.weekday()], start=clock,
                end=f"{int(clock[:2])+duration:02}"+clock[2:], kind=kind, source=SOURCE,
                assignment=None, room=None)


def default_window(family, start, *, allow_nearest=False):
    """Choose a caller-specified family. A matching default never proves an exam is assigned."""
    options = DEFAULT[family]
    m = _minutes(start)
    for t, day, clock in options:
        if t == start:
            return dict(_slot(day, clock, "regular"), family=family, matched=t, nearest=False)
    # No extrapolation beyond published starts or guess whether a section is an evening class.
    if not allow_nearest or not _minutes(options[0][0]) <= m <= _minutes(options[-1][0]):
        return None
    t, day, clock = min(options, key=lambda r: (abs(m-_minutes(r[0])), -_minutes(r[0])))
    return dict(_slot(day, clock, "regular"), family=family, matched=t, nearest=True)


def templates():
    for family, entries in DEFAULT.items():
        for t, _, _ in entries:
            yield default_window(family, t)
    for d, (day, clock) in EVENING.items():
        yield dict(_slot(day, clock, "regular"), family="evening", matched=d)
    for day in (10, 12):
        yield dict(_slot(day, "10:30", "regular"), family="asynchronous", matched=None)
    for day, choices in UNIFORM.items():
        for start in choices:
            yield dict(_slot(day, start, "uniform"), family="departmental", matched=None)


# Source doc, page, numbers attached, day, start, end. No endorsement of room,
# registration eligibility or downstream changes. M 408C 58385/90 and 58415/20
# use the exact short suffixes on the public title plus the P87 URL crosswalk.
KNOWN = (
    ("M 408C", "17399059", 2, ("58355", "58360"), 12, "13:00", "15:00"),
    ("M 408C", "17386634", 8, ("58375", "58380"), 14, "10:30", "12:30"),
    ("M 408C", "17375055", 4, ("58385", "58390"), 14, "08:00", "10:00"),
    ("M 408C", "17384315", 1, ("58405", "58410"), 11, "08:00", "10:00"),
    ("M 408C", "17374131", 4, ("58415", "58420"), 10, "13:00", "15:00"),
    ("M 408C", "17375534", 4, ("58460", "58465"), 11, "13:00", "15:00"),
    ("M 408C", "17371830", 6, ("58470", "58475"), 11, "15:30", "17:30"),
    ("M 408C", "17399053", 2, ("58480", "58485"), 12, "08:00", "10:00"),
    ("M 408C", "17371983", 4, ("58500", "58505"), 10, "19:00", "21:00"),
    ("M 408N", "17403578", 4, ("58750", "58755"), 11, "08:00", "10:00"),
    ("BIO 311C", "17384463", 4, ("51485", "51490", "51495", "51500", "51505", "51510"), 10, "15:30", "17:30"),
    ("BIO 311C", "17384465", 4, ("51625", "51630", "51635", "51640", "51645", "51650"), 12, "15:30", "17:30"),
    ("BIO 311C", "17384468", 4, ("51655", "51660", "51665", "51670", "51675", "51680"), 11, "13:00", "15:00"),
)


def finals():
    """Only complete published intervals. Each group is a clock fact, not a room booking."""
    for course, doc, page, ns, day, start, end in KNOWN:
        when = date(2026, 12, day)
        yield dict(course=course, numbers=list(ns), date=str(when), days=DAYS[when.weekday()],
                   start=start, end=end, source=ROOT+doc+"/", page=page, room=None,
                   kind="syllabus", uniform_authorization=None)
    final = next(e for e in austin_cs312.exams() if e["exam"] == 3)
    yield dict(course=final["course"], numbers=final["listed_numbers"], date=final["date"],
               days=final["weekday"], start=final["start"], end=final["end"],
               source=final["source"], page=final["page"], room=None,
               kind="syllabus", uniform_authorization=None)


def unresolved():
    """Do not repair inconsistent or incomplete evidence by silently filling in defaults."""
    for doc, ns in (("17415943", ["58760", "58765"]), ("17415946", ["58770", "58775"])):
        yield dict(course="M 408N", numbers=ns, date="2026-12-12", stated_day="F", actual_day="S",
                   start="15:30", end="17:30", reason="weekday_conflict", page=4, source=ROOT+doc+"/")
    yield dict(course="M 408C", numbers=["58510", "58515"], date="2026-12-10", start=None,
               end=None, reason="tentative_date_only", page=2, source=ROOT+"17365981/")
    yield dict(course="BIO 311C", numbers=[str(u) for u in range(51425, 51451, 5)],
               date="2026-12-14", start="08:00", end=None, reason="end_missing",
               page=3, source=ROOT+"17363246/")
    for doc, ns in austin_cs312.BIO_LINKS.items():
        yield dict(course="BIO 311C", numbers=list(ns), date="2026-12-10", start=None, end=None,
                   reason="tentative_date_only", page=9, source=ROOT+doc+"/")


def compare(rows, docs):
    """Join complete syllabus intervals to first printed components, without automatic overrides."""
    numbers = {n: e for e in finals() for n in e["numbers"]}
    reg = {q["unique"]: q for q in rows if q["unique"] in numbers}
    links = {q["unique"]: q for q in docs if q["unique"] in numbers}
    if numbers.keys() != reg.keys() or reg.keys() != links.keys():
        raise ValueError("Use P82 and P87 complete snapshots before filtering")
    for u, fact in sorted(numbers.items()):
        q = reg[u]
        link = links[u]
        if (q["course"] != fact["course"] or link["course"] != fact["course"]
                or link["term"] != "2026-fall" or (link["url"] != fact["source"]
                and not (q["course"] == "C S 312" and any(
                    u in ns and link["url"] == ROOT+k+"/" for k, ns in austin_cs312.CS_LINKS.items())))):
            raise ValueError("Recheck public crosswalk")
        m = q["meetings"][0]
        default = default_window(m["days"], m["start"]) if m["days"] in DEFAULT else None
        matches = all(fact[k] == default[k] for k in ("date", "start", "end")) if default else None
        yield dict(unique=u, course=q["course"], syllabus=fact, default=default, agrees=matches)


def conflict_policy(a, b):
    """Only call with independently established type. A syllabus clock alone is insufficient."""
    types = {a, b}
    if types == {"regular", "uniform"}:
        return "attend_regular_use_uniform_makeup"
    if types == {"uniform"}:
        return "one_uniform_makeup"
    if types == {"regular"}:
        return "nondefault_instructor_alternate_or_seek_review"
    return "confirm_types_and_contact_course"


def review(numbers):
    """A per-student scenario. Unknown exams and >3 daily exams are separate from overlaps."""
    ids = set(numbers)
    selected = [e for e in finals() if ids.intersection(e["numbers"])]
    unresolved_ids = sorted(ids.difference(u for e in selected for u in e["numbers"]))
    pairs = []
    for a, b in combinations(selected, 2):
        if a["date"] != b["date"] or max(a["start"], b["start"]) >= min(a["end"], b["end"]):
            continue
        pairs.append(dict(first=sorted(ids.intersection(a["numbers"])),
                          second=sorted(ids.intersection(b["numbers"])), date=a["date"],
                          start=max(a["start"], b["start"]), end=min(a["end"], b["end"])))
    counts = Counter(e["date"] for e in selected)
    return dict(known_intervals=len(selected), unresolved_numbers=unresolved_ids, overlaps=pairs,
                alternate_day_request_dates=sorted(d for d, n in counts.items() if n > 3),
                approved_makeup=None)


def summary():
    return dict(regular_starts=sum(map(len, DEFAULT.values())), evening=len(EVENING), no_timeline=2,
                uniform_starts=sum(map(len, UNIFORM.values())), syllabus_intervals=len(list(finals())),
                covered_numbers=sum(len(e["numbers"]) for e in finals()),
                unresolved_examples=sum(len(e["numbers"]) for e in unresolved()),
                confirmed_shared_room_allocations=None, registrar_overrides=None)


def progress_rows():
    yield dict(school_id="utexas.edu", term="2026-fall", scenario_id="ut_final_clock_evidence",
               run_id="austin-finals-p92-20261226", evidence_type="real_partial",
               artifact_path="university/policies/AUSTIN_FINALS.md", status="reference_only",
               blocker="default_windows_not_final_assignments_no_complete_exam_registrar", coverage=summary())


if __name__ == "__main__":
    print(json.dumps(summary(), indent=2))
