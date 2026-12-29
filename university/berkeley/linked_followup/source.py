"""Public observation layer shared by the constructor and the independent reader."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, asdict
from functools import lru_cache
from itertools import product

from ...campus.protocol import digest
from ...campus.runner import read
from ...policies import berkeley_machine_structures as buildings
from ...policies import berkeley_room_audit as rooms, berkeley_staff, load_profiles
from ...census.faculty_detail.extension import berkeley_econ_dates as dated
from ...census.faculty_detail.extension import berkeley_econ_finals as exams
from ..econ_grid import BASE, DESIGN, evidence

HERE = BASE / "linked_followup"
PROTOCOL = "66e507cde90c1088899b227a3bd5594ab3d2c643172e0553f1dad18978886598"
CFG = read(BASE / "linked.json")
THEORY, METRICS = "21868", "21852"
DISC = tuple(sorted(CFG["discussion_domains"]))
VARIABLE = (THEORY, METRICS, *DISC)
CONTROL = "posted__MW1830"
POLICIES = tuple(CFG["policies"])


def require(test, why):
    if not test:
        raise ValueError(why)


require(digest(CFG) == PROTOCOL, "Changed v3b design")


def pairs():
    left, right = (CFG["timings"][k] for k in (THEORY, METRICS))
    return tuple(a + "__" + b for a, b in product(left, right))


def minute(s):
    hour, minutes = (int(t) for t in s.split(":"))
    require(0 <= hour < 24 and 0 <= minutes < 60, "Invalid local time")
    return 60 * hour + minutes


@dataclass(frozen=True)
class Hold:
    key: str
    course: str
    room: str | None
    days: str
    start: int
    end: int
    first: str | None
    last: str | None
    credits: tuple
    pool: str


@dataclass(frozen=True)
class Exam:
    key: str
    day: str
    start: int
    end: int
    places: tuple


@lru_cache(maxsize=1)
def sources():
    records = {r["ccn"]: r for r in dated.class_rows()}
    raw, catalog = evidence()
    require(set(records) == set(raw), "Dated source mismatch")
    for key, item in records.items():
        first, = raw[key]["meetings"]
        now, = item["meetings"]
        require(all(v == now[k] for k, v in first.items() if v is not None)
                and now["first"] and now["last"], "Class meeting changed")
    teachers = {r["ccn"]: tuple(r["staff_keys"]) for r in berkeley_staff.credits()
                if r["ccn"] in raw}
    require(teachers.keys() == raw.keys(), "Missing credit lookup")
    occupied = {r["meetings"][0]["room"] for r in records.values()} - {"Internet/Online"}
    staff = {tag for ids in teachers.values() for tag in ids}
    # Include degree levels outside the target cohort. An observed use is reserved
    # even when dates are missing. Treat an undated pattern as full regular term.
    other = []
    for item in buildings.enhanced():
        if item["ccn"] in raw:
            continue
        tags = tuple(sorted(staff.intersection(item["staff_keys"])))
        if item["physical_room"] not in occupied and not tags:
            continue
        require(len(item.get("historical_dates") or []) <= 1, "Review split dates")
        first, last = item.get("first"), item.get("last")
        if not first and item.get("historical_dates"):
            (first, last), = item["historical_dates"]
        require(bool(first) == bool(last), "Half-known date span")
        code = item["key"] + "/" + str(item["occurrence"])
        other.append(Hold(code, item["course"], item["physical_room"], item["days"],
                          minute(item["start"]), minute(item["end"]), first, last,
                          tags, item["pool"]))
    # The separate two-lecture-room review amends dates and adds three records.
    # Reconcile duplicate sources at the reservation boundary before coalescing.
    for r in rooms.meetings():
        k = r["ccn"]
        if k in records:
            m, = records[k]["meetings"]
            require(m["room"] == r["room"] and m["days"] == r["days"]
                    and m["start"] == r["start"] and m["end"] + int(m["end"] % 30 == 29)
                    == r["room_end"], "Different ECON room sources")
            continue
        alias = [h for h in other if h.key.split("/")[0] == k and h.room == r["room"]]
        if alias:
            h, = alias
            require(h.days == r["days"] and h.start == r["start"]
                    and h.end + int(h.end % 30 == 29) == r["room_end"]
                    and (not h.first or (h.first, h.last) == (r["first"], r["last"])),
                    "Different outside reservation")
            other.remove(h)
        other.append(Hold(alias[0].key if alias else k + "/1", r["course"], r["room"],
                          r["days"], r["start"], r["end"], r["first"], r["last"],
                          alias[0].credits if alias else (), alias[0].pool if alias else "supplement"))
    require(len(set(h.key for h in other)) == len(other), "Duplicate outside hold")
    tests = tuple(Exam(r["ccn"], r["date"], minute(r["start"]), minute(r["end"]),
                       tuple(r.get("rooms") or ())) for r in buildings.fixed_exams(include_tentative=True))
    finals = {r["ccn"]: r["posted"] for r in exams.course_rows()}
    require(set(finals) == {q["lecture_ccn"] for q in catalog.values()}, "Changed finals")
    profile = load_profiles()[CFG["school_id"]]
    calendar = profile["calendar"]
    require(not any(calendar[k] for k in ("overrides", "windows", "subterms")),
            "Review changed instructional calendar")
    return records, teachers, tuple(sorted(other, key=lambda h: h.key)), tests, finals, profile


def summary():
    records, teachers, outside, tests, finals, profile = sources()
    original = {r["meetings"][0]["room"] for r in records.values()} - {"Internet/Online"}
    classes = [h for h in outside if h.room in original]
    staff = [h for h in outside if h.credits]
    missing = [k for k, v in finals.items() if v is None]
    require(not set(missing) & {evidence()[1][name]["lecture_ccn"]
                                for name in DESIGN["theory"] + DESIGN["metrics"]},
            "Unobserved paired final")
    return dict(
        classes=len(records), rooms=len(original), registrations=DESIGN["expected_registrations"],
        posted_contacts=digest({k: v["meetings"] for k, v in records.items()}),
        additional_room_rows=len(classes), outside_room_rows_by_pool=dict(Counter(h.pool for h in classes)),
        outside_no_date=sum(not h.first for h in classes),
        teaching_labels=len({t for roles in teachers.values() for t in roles}),
        missing_credits=sum(not tags for tags in teachers.values()),
        shared_teaching_rows=len(staff), outside_unknown_place=sum(not h.room for h in staff),
        other_exam_events=len(tests), other_unknown_exam_room=sum(not e.places for e in tests),
        missing_final=sorted(missing), unconfirmed_teaching_permissions=True,
        positive_hold_hash=digest([asdict(h) for h in outside]),
        external_exam_hash=digest([asdict(t) for t in tests]),
        observations=digest([records, teachers, finals, profile]),
    )
