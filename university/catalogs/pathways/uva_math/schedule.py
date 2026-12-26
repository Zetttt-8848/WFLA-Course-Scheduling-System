"""Parse whitelisted public field values, omitting people, enrollment and classroom locations."""
from __future__ import annotations

from collections import Counter
from datetime import date
import re

from ...verify import require


DAYS = {"Mo": "M", "Tu": "T", "We": "W", "Th": "R", "Fr": "F", "Sa": "S", "Su": "U"}
MONTHS = dict(zip("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), range(1, 13), strict=True))
TIME = r"(\d{1,2}:\d\d [AP]M)"
DAY = r"([A-Z][a-z]{2} \d{1,2})"
MEETING = re.compile(r"(?:"+DAY+r" · )?([a-zA-Z|]+) · "+TIME+" - "+TIME)
COMPONENT = re.compile(r"· ([A-Za-z ]+) \((\d+(?:\.\d+)?) Units?\)")
CAPACITY = re.compile(r"capacity=(\d+)(?: combined_capacity=(\d+))?")
RANGE = re.compile(DAY+" - "+DAY)


def minute(text):
    hhmm, suffix = text.split()
    hour, minute_ = map(int, hhmm.split(":"))
    require(1 <= hour <= 12 and 0 <= minute_ < 60 and suffix in {"AM", "PM"}, "invalid 12-hour timestamp")
    return 60*((hour % 12)+(12 if suffix == "PM" else 0))+minute_


def clock(value):
    return f"{value//60:02d}:{value%60:02d}"


def day(year, s):
    month, d = s.split()
    return date(year, MONTHS[month], int(d))


def meeting(year, text, n, span):
    single, pattern, start, end = MEETING.fullmatch(text).groups()
    weekdays = "".join(DAYS[s] for s in pattern.split("|"))
    require(len(set(weekdays)) == len(weekdays), "repeated weekday")
    if single:
        first = last = day(year, single)
        require(weekdays == "MTWRFSU"[first.weekday()], "single date/day discrepancy")
        dated = True
    else:
        require(span is not None, "weekly record without visible date bounds")
        first, last = span
        require(first < last, "date order")
        dated = False
    a, b = minute(start), minute(end)
    require(a < b, "time order")
    return {"line": n, "first": first.isoformat(), "last": last.isoformat(),
            "days": weekdays, "start": clock(a), "end": clock(b), "minutes": b-a,
            "time12": [start[:-3], end[:-3]], "single_date": dated}


def roster(page, key, term):
    """Section order, meeting order and printed date span are retained."""
    year = int(term[:4])
    code = row = span = None
    independent = Counter()
    output = []
    seen = set()
    for n, text in sorted(page.items()):
        if text.startswith("### "):
            require(term.split("_")[1].title()+" "+str(year) in text, "term label")
        elif re.fullmatch(r"[A-Z]{2,5} \d{4}", text):
            code = text
            require(1000 <= int(code.split()[-1]) < 5000, "course outside undergraduate scope")
        elif text.startswith("· Independent Study"):
            require(code, "orphan study group")
            independent[code] += 1
        elif re.fullmatch(r"\d{5}", text):
            require(code and text not in seen, "missing course or duplicate class number")
            seen.add(text)
            row = {"source": key, "line": n, "term": term, "course": code, "class_id": text, "meetings": [],
                   "capacity": None, "combined_capacity": None}
            output.append(row)
            span = None
        elif re.fullmatch(r"\d{3}", text):
            require(row and "section" not in row, "duplicate section")
            row["section"] = text
        elif m := COMPONENT.fullmatch(text):
            require(row and "component" not in row, "unexpected component")
            row.update(component=m[1], units=float(m[2]) if "." in m[2] else int(m[2]))
        elif m := CAPACITY.fullmatch(text):
            require(row and row["capacity"] is None, "duplicate capacity")
            row.update(capacity=int(m[1]), capacity_line=n, combined_capacity=int(m[2]) if m[2] else None)
        elif m := RANGE.fullmatch(text):
            span = tuple(day(year, d) for d in m.groups())
        elif MEETING.fullmatch(text):
            row["meetings"].append(meeting(year, text, n, span))
        else:
            raise ValueError(f"unexpected schedule field {key} L{n}")
    for section in output:
        require(section.get("section") and section.get("component") and section["capacity"] is not None,
                "missing class metadata")
        require(section["meetings"], f"missing clock for {section['class_id']}")
    return output, dict(independent)


def snapshot(page):
    require("2026-12-21 15:07 EST" in page[26] and "12-hour" in page[30], "department snapshot")
    code = units = pending = None
    snapshots = {}
    nights = {}
    for n, s in sorted(page.items()):
        if n < 32 or n == 1094:
            continue
        if re.fullmatch(r"MATH \d{4}", s):
            code = s
            units = None
        elif re.fullmatch(r"\d units", s):
            units = int(s[0])
        elif s.startswith("* ### "):
            pending = {"course": code, "section": s[-3:], "line": n, "capacity": None,
                       "component": "Discussion" if "Discussion" in s else "Lecture", "course_units": units}
        elif re.fullmatch(r"\d{5}", s):
            require(s not in snapshots and pending is not None, "snapshot class numbering")
            snapshots[s] = pending
        elif m := re.fullmatch(r"([a-zA-Z]+) (\d+:\d\d)–(\d+:\d\d)", s):
            pattern = "MoWeFr" if m[1] == "MWF" else m[1]
            pending.update(days="".join(DAYS[v] for v in re.findall(r"[A-Z][a-z]", pattern)), time12=[m[2], m[3]])
        elif m := CAPACITY.fullmatch(s):
            pending["capacity"] = int(m[1])
        elif s in {"Class number", "Meetings"}:
            continue
        elif m := re.fullmatch(r"(\d{4})(-\d+/\d+ only| all sections): (\w\w) (\d+:\d+)–(\d+:\d+) pm(?:, (.+))?\.", s):
            nights["MATH "+m[1]] = {"line": n, "lecture_sections": m[2].split()[0][1:].split("/")
                                    if m[2].startswith("-") else None,
                                    "days": DAYS[m[3]], "start": clock(minute(m[4]+" PM")),
                                    "end": clock(minute(m[5]+" PM")),
                                    "dates": [day(2027, d).isoformat() for d in m[6].split(", ")] if m[6] else []}
        else:
            raise ValueError(f"unexpected snapshot field L{n}")
    return snapshots, nights


def crosscheck(rows, detailed, nights):
    regular = [r for r in rows if r["component"] != "Special Session"]
    require({r["class_id"] for r in regular} == set(detailed), "department class set differs")
    checks = Counter()
    for r in rows:
        code = r["course"]
        if r["component"] == "Special Session":
            night = nights[code]
            for session in r["meetings"]:
                require(all(session[k] == night[k] for k in ("days", "start", "end")), "night clock")
            require([s["first"] for s in r["meetings"] if s["single_date"]] == night["dates"], "night dates")
            r["snapshot_line"] = night["line"]
            checks["special_sessions_same_course_and_clock"] += 1
            continue
        entry = detailed[r["class_id"]]
        require(all(entry[k] == r[k] for k in ("course", "section", "component")), "identity mismatch")
        require(len(r["meetings"]) == 1 and all(entry[k] == r["meetings"][0][k] for k in ("days", "time12")),
                "regular clock notation mismatch")
        r["snapshot_line"] = entry["line"]
        checks["same_identity_and_12h_clock"] += 1
        if r["component"] == "Lecture":
            require(entry["course_units"] == r["units"], "printed units")
            r["department_capacity"] = entry["capacity"]
            checks["lecture_equal_capacity" if r["capacity"] == entry["capacity"] else "lecture_capacity_diff"] += 1
    return dict(checks)
