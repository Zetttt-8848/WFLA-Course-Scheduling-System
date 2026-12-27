"""Fall 2026 undergraduate section-level classroom roles. Identities are never exported."""
from __future__ import annotations

from functools import lru_cache
import re

from university.policies import offerings, rosters
from ..common import check, digest, get, source_record
from .audit import progress, read

FILE = "section_roles.json"
CORNELL, CMU, PRINCETON = "cornell.edu", "cmu.edu", "princeton.edu"
URLS = {
    CORNELL: "https://www.cs.cornell.edu/courses/cs1110/2026fa/info/sections/",
    CMU: "https://www.cs.cmu.edu/~112/syllabus.html",
    PRINCETON: "https://www.cs.princeton.edu/courses/archive/fall26/cos316/precepts.html",
}
COURSES = {CORNELL: "CS 1110", CMU: "15-112", PRINCETON: "COS 316"}


def _text(node):
    return " ".join(node.get_text(" ").split())


def _table(page, header):
    found = []
    for table in page.find_all("table"):
        rows = [tr.find_all(["th", "td"]) for tr in table.find_all("tr")]
        if rows and list(map(_text, rows[0])) == header:
            found.append([cells for cells in rows[1:] if cells])
    check(len(found) == 1 and all(len(cells) == len(header) for cells in found[0]),
          "Section table format changed")
    return found[0]


def _count(cell):
    # Reduce the designated staff cell to a count before serializing any facts.
    value = _text(cell)
    check(value and not re.search(r"[/;&]|\b(?:and|tba|tbd|staff)\b", value, flags=re.I)
          and all(x.strip() for x in value.split(",")), "Review role separator or placeholder")
    return value.count(",") + 1


def _minute(value):
    h, m = map(int, value.split(":"))
    check(0 <= h < 24 and 0 <= m < 60, "24-hour clock")
    return h * 60 + m


def _clock(value, duration):
    # Cornell omits the start meridiem. Require a unique interpretation,
    # then match every resulting time to the independently archived roster.
    m = re.fullmatch(r"(\d\d?):(\d\d)\s*(am|pm)?\s*[-–]\s*(\d\d?):(\d\d)\s*(am|pm)", value)
    check(m and all(1 <= int(m[i]) <= 12 for i in (1, 4))
          and all(0 <= int(m[i]) <= 59 for i in (2, 5)), "12-hour clock")

    def minutes(h, mm, ap):
        return (int(h) % 12 + 12 * (ap == "pm")) * 60 + int(mm)

    end = minutes(*m.groups()[3:])
    starts = [minutes(m[1], m[2], ap) for ap in ([m[3]] if m[3] else ("am", "pm"))]
    feasible = [start for start in starts if end - start == duration]
    check(len(feasible) == 1, "Duration or meridiem changed")
    return [f"{t // 60:02d}:{t % 60:02d}" for t in (feasible[0], end)]


def _entry(section, component, days, time, room, role, slots, *, duration=50, ref=None, listed_after=None):
    start, end = _clock(time, duration)
    return dict(section=section, component=component, days=days, start=start, end=end, room=room,
                posted_role=role, listed_slots=slots, course_page_ref=ref, listed_after=listed_after)


def _cornell(page):
    check("CS 1110 Fall 2026" in _text(page) and "must attend your assigned lecture" in _text(page)
          and "Tuesday-Thursday or Wednesday-Friday" in _text(page), "Review course and meeting rules")
    out = []
    for cells in _table(page, ["Lecture", "Course No.", "Day", "Time", "Where"]):
        number, ref, days, time, room = map(_text, cells)
        check(days == "Tue - Thu", "Lecture pattern")
        out.append(_entry(number.zfill(3), "lecture", "TR", time, room, None, None, ref=ref))
    for number, days, time, room, staff in _table(page, ["Section", "Day", "Time", "Where", "Instructor"]):
        pattern = {"Tue-Thu": "TR", "Wed-Fri": "WF"}[_text(days)]
        out.append(_entry(_text(number), "discussion_lab", pattern, _text(time), _text(room),
                          "Instructor", _count(staff)))
    return {"assigned_lecture_required": True, "sections": out}


def _cmu(page):
    check("15-112" in _text(page) and "Fall 2026" in _text(page), "Review 15-112 edition")
    out = []
    parent = None
    for number, days, staff, time, room in _table(page, ["Section", "Days", "Lecturer / TAs", "Time", "Room"]):
        number = _text(number)
        if number.startswith("Lecture "):
            check(_text(days) == "T/R", "Lecture pattern")
            parent = number
            out.append(_entry(number, "lecture", "TR", _text(time), _text(room),
                              "Lecturer", _count(staff), duration=80))
        else:
            check(parent and _text(days) == "W", "Recitation pattern")
            out.append(_entry(number, "recitation", "W", _text(time), _text(room),
                              "TA", _count(staff), listed_after=parent))
    return {"assigned_lecture_required": None, "sections": out}


def _princeton(page):
    dates = re.findall(r"\b2026-\d\d-\d\d\b", _text(page.find("table")))
    check("COS 316" in _text(page) and dates, "Precept edition")
    out = []
    for number, staff, when, room in _table(page, ["Section", "TA", "Time", "Location"]):
        day, time = _text(when).split(", ")
        out.append(_entry(_text(number), "precept", {"Th": "R", "F": "F"}[day],
                          time, _text(room), "TA", _count(staff)))
    return {"assigned_lecture_required": None, "sections": out, "topic_table_dates": dates}


def collect():
    from bs4 import BeautifulSoup

    data = {"sources": {}, "facts": {}}
    for school, url in URLS.items():
        raw = get(url)
        page = BeautifulSoup(raw, "html.parser")
        fact = {CORNELL: _cornell, CMU: _cmu, PRINCETON: _princeton}[school](page)
        data["sources"][school] = source_record(url, raw, fact)
        data["facts"][school] = fact
    return data


@lru_cache(maxsize=1)
def _roster():
    data = [r for r in rosters.meetings(CORNELL) if r["course"] == COURSES[CORNELL]]
    check(len(data) == 22 and len({r["ref"] for r in data}) == len({r["section"] for r in data}) == 22,
          "Cornell course section keys")
    return {r["section"]: r for r in data}


@lru_cache(maxsize=1)
def _inventory():
    rows = list(offerings.rooms(CMU))
    check(len(rows) == len({r["room_id"] for r in rows}), "CMU room key collision")
    return {r["building"] + " " + r["room"]: r for r in rows if r["edition"].startswith("S26")}


def _link(school, r):
    x = dict(school_id=school, term="2026-fall", course=COURSES[school], source=URLS[school], **r,
             ref=None, first=None, last=None, status_code=None, registry_source=None, group_id=None,
             previous_room_capacity=None, previous_room_edition=None, previous_room_source=None,
             enrollment_limit=None, staff_availability=None)
    if school == CORNELL:
        other = _roster()[r["section"]]
        check(other["term"] == x["term"] and other["career"] == "UG" and other["required"] == ["LEC", "DIS"]
              and other["group_id"] == "CS 1110/1" and other["type"] ==
              {"lecture": "LEC", "discussion_lab": "DIS"}[r["component"]]
              and all(r[k] == other[k] for k in ("days", "start", "end"))
              and (r["course_page_ref"] is None or r["course_page_ref"] == other["ref"]),
              "Unmatched Cornell roster record")
        x.update(registry_source=other["source"], **{k: other[k] for k in
                 ("ref", "first", "last", "status_code", "group_id")})
    if school == CMU and r["room"] in _inventory():
        room = _inventory()[r["room"]]
        x.update(previous_room_capacity=room["capacity"], previous_room_edition=room["edition"],
                 previous_room_source=room["source"])
    return x

def _summary(school, linked):
    known = [r for r in linked if r["posted_role"]]
    assigned = [r for r in known if r["component"] != "lecture"]
    minutes = {(r["section"]): (_minute(r["end"]) - _minute(r["start"])) * len(r["days"]) for r in linked}
    weekly = sum(r["listed_slots"] * minutes[r["section"]] for r in assigned)
    lecture = [r for r in known if r["component"] == "lecture"]
    peak = 0
    for day in "MTWRF":
        meetings = [r for r in linked if day in r["days"]]
        for t in {r["start"] for r in meetings}:
            current = [r for r in meetings if r["start"] <= t < r["end"]]
            check(len(current) == len({r["room"] for r in current}), "Same room used simultaneously")
            peak = max(peak, sum(r["listed_slots"] for r in current if r in assigned))
    prefix = "lab_instructor" if school == CORNELL else "ta"
    result = {
        "term": "Fall 2026", "sections": len(linked), "classes_with_posted_role": len(known),
        "distinct_room_labels": len({r["room"] for r in linked}),
        "weekly_room_minutes": sum(minutes.values()),
        f"{prefix}_section_slots": sum(r["listed_slots"] for r in assigned),
        f"{prefix}_weekly_slot_minutes": weekly,
        f"{prefix}_peak_concurrent_slots": peak,
    }
    if school == CORNELL:
        result.update(registry_refs=len({r["ref"] for r in linked}),
                      registry_status_C=sum(r["status_code"] == "C" for r in linked))
    if school == CMU:
        result.update(lecturer_section_slots=sum(r["listed_slots"] for r in lecture),
                      lecturer_weekly_slot_minutes=sum(r["listed_slots"] * minutes[r["section"]] for r in lecture),
                      prior_room_capacity_matches=sum(r["previous_room_capacity"] is not None for r in linked))
    return result


def validate(data):
    check(set(data["facts"]) == set(data["sources"]) == set(URLS), "Campus coverage")
    stats = {}
    for school, url in URLS.items():
        src = data["sources"][school]
        fact = data["facts"][school]
        check(src["url"] == url and src["selected_sha256"] == digest(fact), school)
        check(fact["assigned_lecture_required"] is (True if school == CORNELL else None),
              "Assigned lecture rule")
        if school == PRINCETON:
            check(fact["topic_table_dates"] == ["2026-" + d for d in
                  ("09-03", "09-10", "09-17", "09-24", "10-01", "10-08", "10-29", "11-05", "11-12", "11-19")],
                  "Review Princeton topics")
        sections = fact["sections"]
        expected = {
            CORNELL: ["001", "002"] + [str(i) for i in range(201, 221)],
            CMU: ["Lecture 1", *"ABCDEFGHIJK", "Lecture 2", *"MNOPQSTU"],
            PRINCETON: ["P01", "P03", "P04"],
        }
        check([r["section"] for r in sections] == expected[school], "Section coverage")
        for r in sections:
            s = r["section"]
            if school == CORNELL:
                lec = s.startswith("0")
                role = ("lecture", None, None) if lec else ("discussion_lab", "Instructor", 1)
                check(r["course_page_ref"] == {"001": "17236", "002": "17237"}.get(s), "Lecture reference")
                check(r["room"] in {"Baker Library 200", "Uris Hall G01", "Phillips Hall 318", "Carpenter Hall B04"},
                      "Cornell classroom label")
            elif school == CMU:
                lec = s.startswith("Lecture")
                role = ("lecture", "Lecturer", 1) if lec else ("recitation", "TA", 3 if s in "DFNSTU" else 2)
                check(r["days"] == ("TR" if lec else "W"), "CMU days")
                check(r["listed_after"] == (None if lec else "Lecture 1" if s < "M" else "Lecture 2"),
                      "CMU recitation order")
            else:
                role = ("precept", "TA", 1)
                check(r["days"] == ("F" if s == "P04" else "R") and r["room"] == "Friend 112", "Precept")
            check((r["component"], r["posted_role"], r["listed_slots"]) == role, "Role counts")
            check(r["room"] and _minute(r["end"]) - _minute(r["start"]) ==
                  (80 if school == CMU and role[0] == "lecture" else 50), "Room or duration")
        linked = [_link(school, r) for r in sections]
        stats[school] = _summary(school, linked)
    a, b, c = (stats[k] for k in URLS)
    check(a["registry_refs"] == 22 and a["registry_status_C"] == 1 and a["lab_instructor_weekly_slot_minutes"] == 2000
          and a["lab_instructor_peak_concurrent_slots"] == 2, "Cornell totals")
    check(b["prior_room_capacity_matches"] == 20 and b["ta_weekly_slot_minutes"] == 2200
          and b["ta_peak_concurrent_slots"] == 6 and b["lecturer_weekly_slot_minutes"] == 320, "CMU totals")
    check(c["ta_weekly_slot_minutes"] == 150 and c["ta_peak_concurrent_slots"] == 1, "Princeton totals")
    return stats


def rows():
    data = read(FILE)
    validate(data)
    for school in URLS:
        for r in data["facts"][school]["sections"]:
            yield _link(school, r)


def weekly_tasks():
    """One classroom event per weekday, with anonymous staffed role counts and no extra availability."""
    for r in rows():
        for day in r["days"]:
            yield {**r, "day": day, "duration_minutes": _minute(r["end"]) - _minute(r["start"])}


def progress_rows():
    for school, row in validate(read(FILE)).items():
        yield from progress({"school_id": school}, [row], "fall26_course_section_role_demand", FILE,
                            "课堂岗位按课程网站逐班计数，未去重。无任职资格、空闲时段、缺席与实际报名数据。")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "replay"))
    mode = parser.parse_args().mode
    d = read(FILE)
    summary = validate(d)
    changed = []
    if mode == "replay":
        new = collect()
        check(validate(new) == summary and new["facts"] == d["facts"], "Reread differs")
        changed = [k for k in URLS if d["sources"][k]["observed_sha256"] !=
                   new["sources"][k]["observed_sha256"]]
    print({"mode": mode, "schools": len(summary), "changed_raw_same_selected": changed})
