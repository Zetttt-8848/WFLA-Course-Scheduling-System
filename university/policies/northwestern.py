"""Northwestern Fall 2026 class descriptions, curriculum matches and partial bundles."""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date
import json
from pathlib import Path
from urllib.parse import unquote

from . import DAYS, _clock, _days
from .northwestern_extract import CATALOG, ROOT, UNITS
from .offerings import rooms


DATA = Path(__file__).with_name("northwestern-fall")
SCHOOL = "northwestern.edu"


def _data(key):
    return json.loads((DATA / (key + ".json")).read_text("utf8"))


def catalog():
    """Only literal matches to exact subject and course labels on the undergraduate index."""
    data = _data("catalog")
    found = defaultdict(list)
    for p in data["pages"]:
        if (not p["source"].startswith(CATALOG)
                or p["source"].removeprefix(CATALOG) not in data["links"]):
            raise ValueError("Unknown catalog link")
        for course in p["matches"]:
            found[course].append(p["source"])
    return dict(found)


def details():
    return _data("details")


def _catalog_rows():
    index = _data("index")
    if (index["school_id"] != SCHOOL or index["term"] != "2026-fall"
            or index["source"] != ROOT or index["units"] != list(UNITS)):
        raise ValueError("Wrong edition")
    for unit in UNITS:
        data = _data(unit)
        if (unit not in index["listed"] or data["source"] != ROOT + "/" + unit
                or len(data["subjects"]) != len(data["pages"])):
            raise ValueError("Invalid school index")
        for subject, page in zip(data["subjects"], data["pages"]):
            if page["source"] != data["source"] + "/" + subject:
                raise ValueError("Wrong subject URL")
            for fields in page["rows"]:
                if fields[0] != subject:
                    raise ValueError("Mismatched course subject")
                yield unit, page, fields


def sections():
    """One distinct class number. A timetable listing is not a registration certificate."""
    refs = details()
    byid = refs["details"].copy()
    by_course = catalog()
    room_data = {r["room"]: r for r in rooms(SCHOOL)}
    seen = set()
    for unit, page, (code, number, ref, section, state, slots) in _catalog_rows():
        if (ref in seen or state not in {"timed", "tba", "unparsed"}
                or (state == "timed") != bool(slots)):
            raise ValueError("Repeated ID or unrecognised state")
        seen.add(ref)
        subject = unquote(code)
        course = subject + " " + number
        source = page["source"] + "/" + ref
        detail = byid.pop(ref, None)
        room = lookup = None
        if detail is not None:
            if (detail["source"] != source or detail["subject"] != subject
                    or detail["course"] != number or detail["section"] != section
                    or len(detail.get("exams", [])) + 1 != len(slots)):
                raise ValueError("Review mismatched class detail")
            room = detail["room"]
            lookup = room_data.get(refs["aliases"].get(room, room))
        for days, start, end in slots:
            _days(days)
            _clock(start, end)
        meetings_list = []
        for i, (days, start, end) in enumerate(slots):
            day = None
            if detail and i:
                day = detail["exams"][i - 1]
                if DAYS[date.fromisoformat(day).weekday()] != days:
                    raise ValueError("Midterm date and day disagree")
            if day:
                role = "midterm"
            elif detail:
                role = "class_clock"
            elif len(slots) == 1:
                role = "single_listing"
            else:
                role = "multiple_review"
            meetings_list.append({"days": days, "start": start, "end": end,
                                  "role": role, "date": day, "room": None if day else room})
        department_days = refs["department_days"].get(number) if subject == "CHEM" else None
        yield {
            "school_id": SCHOOL, "term": "2026-fall", "unit": unit,
            "subject": subject, "course": course, "number": number, "class_number": ref,
            "section": section, "source": source, "index_source": page["source"],
            "retrieved": page["retrieved"], "status": state, "slots": meetings_list,
            "ug_catalog": by_course.get(course, []), "class_detail": detail,
            "department_days": department_days,
            "days_disagree": (slots[0][0] != department_days if department_days and slots else None),
            "duplicate_clock": len(set(tuple(t) for t in slots)) < len(slots),
            "room_evidence": lookup, "first": None, "last": None,
            "section_max": None, "seat_available": None, "eligibility_verified": None,
        }
    if byid:
        raise ValueError("Unmatched detail rows")


def meetings():
    """Published clock entries only; exact exam dates are distinct from teaching bounds."""
    for row in sections():
        for i, slot in enumerate(row.pop("slots"), 1):
            yield dict(row, **slot, slot_index=i, room_evidence=(
                row["room_evidence"] if slot["role"] != "midterm" else None))


def pairs():
    """Check both directions and the Chemistry department against the two official class IDs.

    A supported pair is a necessary condition. The roster of actual afternoon
    laboratory assignments and discussion sections is incomplete.
    """
    rules = details()
    rows = {r["class_number"]: r for r in sections() if r["class_detail"]}
    for ref, r in rows.items():
        d = r["class_detail"]
        if not d.get("requires"):
            continue
        target = rows[d["requires"]]
        if target["class_detail"]["requires"] == ref:
            if r["number"] not in rules["departmental_lab"]:
                continue
            mutual = True
        else:
            mutual = False
        if r["number"] in rules["departmental_lab"]:
            lecture, lab = r, target
        else:
            lecture, lab = target, r
        endorsed = rules["departmental_lab"].get(lecture["number"]) == lab["number"]
        yield {
            "reference": ref, "target": d["requires"], "lecture": lecture, "lab": lab,
            "bidirectional": mutual, "department_agrees": endorsed,
            "status": "necessary_pair" if mutual and endorsed else "contradiction_review",
            "lab_afternoon_choices": rules["afternoon_lab_day_options"].get(lab["number"]),
            "discussion_start_choices": rules["discussion_start_options"].get(lecture["number"]),
            "complete_clock": False, "verified_enrollment": None,
        }


def check_business(ref, completed):
    """Check two independent credit groups only; valid substitutions need separate approval."""
    meta = details()
    detail = meta["details"].get(ref)
    if not detail or not detail.get("business_prerequisite"):
        raise KeyError(ref)
    if isinstance(completed, str):
        raise ValueError("Supply a sequence of approved credit codes")
    credits = set(completed)
    return {"missing_groups": [g for g in meta["business_prerequisite_groups"]
                               if not credits.intersection(g)],
            "discussion_required": detail.get("discussion_required"),
            "source": detail["source"], "eligibility_verified": None}


def summarize():
    rows = list(sections())
    scoped = [r for r in rows if r["ug_catalog"]]
    all_slots = [t for r in rows for t in r["slots"]]
    cat = _data("catalog")
    return {
        "units": len(UNITS),
        "subject_indexes": sum(len(_data(k)["pages"]) for k in UNITS),
        "indexes_with_listings": sum(bool(p["rows"]) for k in UNITS for p in _data(k)["pages"]),
        "catalog_index": len(cat["links"]),
        "catalog_pages": len(cat["pages"]),
        "class_numbers": len(rows),
        "codes": len({r["course"] for r in rows}),
        "states": dict(Counter(r["status"] for r in rows)),
        "timed_entries": len(all_slots),
        "multiple_listings": sum(len(r["slots"]) > 1 for r in rows),
        "repeated_clocks": sum(r["duplicate_clock"] for r in rows),
        "ug_match": len(scoped),
        "ug_match_timed": sum(bool(r["slots"]) for r in scoped),
        "ug_match_single": sum(len(r["slots"]) == 1 for r in scoped),
        "ug_match_entries": sum(len(r["slots"]) for r in scoped),
        "class_detail": sum(bool(r["class_detail"]) for r in rows),
        "room_lookup": sum(bool(r["room_evidence"]) for r in rows),
        "dated_exam_rows": sum(t["role"] == "midterm" for t in all_slots),
        "chemistry_day_mismatch": sum(bool(r["days_disagree"]) for r in rows),
        "links": dict(Counter(r["status"] for r in pairs())),
    }


if __name__ == "__main__":
    print(json.dumps(summarize(), indent=2))
