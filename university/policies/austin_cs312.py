"""Fall 2026 Austin CS 312 registration-number and assessment evidence, P89."""
from __future__ import annotations

from copy import deepcopy
from datetime import date
from hashlib import sha256
import json
from pathlib import Path

from . import austin_revisions
from . import DAYS

ROOT = austin_revisions.ROOT
CS_HASH = "6e8e0e376ecf053ea48a59feb61691d12f6a8f4b50eb1c4c11969dec8ac02601"
BIO_HASH = austin_revisions.DIGESTS["17364720"]
# Documents printed in the P87 syllabus column, grouped by exact enrollment numbers.
CS_LINKS = {
    "17399111": ("54905", "54910", "54915"),
    "17399112": ("54925", "54930", "54940"),
    "17399113": ("54920", "54945", "54950", "54955"),
}
BIO_LINKS = {
    "17364716": ("51395", "51400", "51405", "51410", "51415", "51420"),
    "17364719": ("51515", "51520", "51525", "51530", "51535", "51540"),
    "17364720": ("51715", "51720", "51725", "51730", "51735", "51740"),
}
HASHES = {**{k: BIO_HASH for k in BIO_LINKS}, "17399112": CS_HASH, "17399113": CS_HASH}
# p.1 shows three clocks/rooms, not a unique-number-to-lecture crosswalk.
LECTURES = {
    "09:00": ("10:00", "MEZ", "1.306"),
    "10:00": ("11:00", "UTC", "4.134"),
    "14:00": ("15:00", "RLP", "0.130"),
}
# p.4 required Monday section and room. No use of adjacent numbers to fill gaps.
MONDAY = {
    "54905": ("11:00", "12:00", "SZB", "3.802"),
    "54910": ("12:00", "13:00", "JES", "A305A"),
    "54915": ("13:00", "14:00", "JES", "A216A"),
    "54945": ("09:00", "10:00", "JGB", "2.202"),
    "54920": ("12:00", "13:00", "PHR", "2.114"),
    "54950": ("13:00", "14:00", "GDC", "1.406"),
    "54955": ("14:00", "15:00", "PMA", "7.114"),
    "54925": ("10:00", "11:00", "JGB", "2.202"),
    "54930": ("11:00", "12:00", "JES", "A307A"),
    "54940": ("16:00", "17:00", "GDC", "2.210"),
}
EXAMS = (
    ("2026-09-30", "2026-10-07", "18:30", "20:30"),
    ("2026-11-04", "2026-11-11", "18:30", "20:30"),
    ("2026-12-10", "2026-12-14", "09:00", "11:00"),
)


def exams(*, include_retakes=False):
    """One course-wide date per assessment, not one new room per registration."""
    for i, (first, retake, start, end) in enumerate(EXAMS, 1):
        for optional, when in ((False, first), (True, retake)):
            if not optional or include_retakes:
                yield dict(course="C S 312", exam=i, optional_retake=optional, date=when,
                           weekday=DAYS[date.fromisoformat(when).weekday()], start=start, end=end,
                           page=3, source=ROOT+"17399112/", room=None,
                           listed_numbers=sorted(MONDAY), joint_capacity=None)


def exam_conflicts(row, *, include_retakes=False):
    """Dated overlap with weekly candidate classes. No final-exam calendar assumptions."""
    for m in row["meetings"]:
        dates = m.get("candidate_dates", m.get("dates"))
        if not dates or not m["start"]:
            continue
        for event in exams(include_retakes=include_retakes):
            if event["date"] in dates and max(m["start"], event["start"]) < min(m["end"], event["end"]):
                yield dict(affected=row["unique"], component=m["index"], **event)


def evidence(rows, docs):
    """Join actual course/time labels. Room modification uses original MWF clock."""
    links = {r["unique"]: r for r in docs if r["course"] in ("C S 312", "BIO 311C")}
    for d, group in {**CS_LINKS, **BIO_LINKS}.items():
        if any(links[u]["url"] != ROOT+d+"/" for u in group):
            raise ValueError("Changed HB link")
    by_number = {u: d for d, group in CS_LINKS.items() for u in group}
    found = set()
    for r in rows:
        if r["course"] != "C S 312" or r["unique"] not in MONDAY:
            continue
        u = r["unique"]
        head, attached = r["meetings"]
        if (u in found or head["days"] != "MWF" or head["start"] not in LECTURES
                or head["end"] != LECTURES[head["start"]][0] or attached["days"] != "M"
                or tuple(attached[k] for k in ("start", "end", "building", "room")) != MONDAY[u]):
            raise ValueError("Recheck CS clock matching")
        found.add(u)
        _, building, room = LECTURES[head["start"]]
        yield dict(unique=u, printed=[head["building"], head["room"]], by_clock=[building, room],
                   location_change=(head["building"], head["room"]) != (building, room),
                   directly_checked=by_number[u] in HASHES, document=links[u]["url"],
                   assigned_lecture_confirmed=None)
    if found != set(MONDAY):
        raise ValueError("Missing comparable CS numbers")


def overlay(rows, docs):
    """Only the four CS lecture-room scenarios. Keep all print-only records separately."""
    rows = list(rows)
    changes = {e["unique"]: e for e in evidence(rows, docs) if e["location_change"]}
    for r in rows:
        detail = changes.get(r["unique"])
        if detail is None:
            yield r
        else:
            item = deepcopy(r)
            head = item["meetings"][0]
            head.update(building=detail["by_clock"][0], room=detail["by_clock"][1],
                        room_basis="lecture_clock_sensitivity", document=detail["document"], document_page=1)
            yield item


def verify_directory(directory):
    base = Path(directory)
    for number, expected in HASHES.items():
        if sha256((base / (number+".pdf")).read_bytes()).hexdigest() != expected:
            raise ValueError("Changed public syllabus")
    return len(HASHES)


def summary():
    return dict(printed=12, indexed=10, required_monday_numbers=len(MONDAY), distinct_lecture_clocks=3,
                direct_links_with_verified_file=sum(len(g) for k, g in CS_LINKS.items() if k in HASHES),
                lecture_room_candidates_changed=4, regular_exams=len(EXAMS), optional_retakes=len(EXAMS),
                bio_related_numbers_rechecked=sum(len(g) for k, g in BIO_LINKS.items() if k != "17364720"),
                exam_capacity=None, admission_rights=None)


def progress_rows():
    yield dict(school_id="utexas.edu", term="2026-fall", scenario_id="ut_cs312_exams_and_lecture_rooms",
               run_id="austin-cs312-p89-20261226", evidence_type="real_partial",
               artifact_path="university/policies/AUSTIN_CS312.md", status="reference_only",
               blocker="lecture_clock_assignment_exam_room_and_capacity_not_explicit", coverage=summary())


if __name__ == "__main__":
    print(json.dumps(summary(), indent=2))
