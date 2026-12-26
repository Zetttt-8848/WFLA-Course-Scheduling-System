"""Read public timetable facts only, never credentials, rosters or student records."""
from __future__ import annotations

from collections import Counter
from pathlib import Path
import json
import re

from ...model import digest, packed
from ...verify import require
from ..uva_math.schedule import CAPACITY, COMPONENT, DAY, MEETING, RANGE, day, meeting


TERMS = {"1268": "2026_fall", "1272": "2027_spring"}
GROUPS = {
    "APMA": ("APMA",),
    "BME": ("BME",),
    "CEE": ("CE",),
    "CHE": ("CHE",),
    "CrossDisciplinary": ("ENGR",),
    "ECE": ("CPE", "ECE"),
    "EngCompSci": ("CS",),
    "MAE": ("MAE",),
    "MSE": ("MSE",),
    "STS": ("STS",),
    "SystemsAndInformationEngineering": ("EBUS", "SYS"),
    "Chemistry": ("CHEM",),
    "Physics": ("PHYS",),
}
PREFIX = {"CHE", "MSE", "BME", "APMA", "STS", "Chemistry", "Physics"}
LEVEL = "https://registrar.virginia.edu/faculty-staff/course-numbering-scheme"
URLS = {f"{tid}-{group}": f"https://hooslist.virginia.edu/{tid}/Group/{group}"
        for tid in TERMS for group in GROUPS}
COMPONENTS = {"Lecture", "Laboratory", "Workshop", "Studio", "Discussion", "Practicum", "Seminar"}


def parse(key, evidence):
    tid, group = key.split("-")
    term = TERMS[tid]
    year = int(term[:4])
    status = "undergrad_prefix" if group in PREFIX else "group"
    require(evidence["url"] == URLS[key] and evidence["status"] == status, "unexpected source")
    header = "### "+term[5:].title()+" "+term[:4]+" "
    rows = evidence["rows"]
    end = evidence["checked_through"]
    require(rows and rows[0][2].startswith(header) and rows[0][2].endswith(" Class Schedule"), "wrong term")
    courses, out, subjects = [], [], []
    counts = Counter()
    pending = date_line = current = code = course_line = None
    prev = rows[0][0]
    for n, _, text in rows[1:]:
        require(prev < n <= end, "overlap or shift of indexed locator")
        prev = n
        if pending is not None:
            if re.fullmatch(DAY, pending):
                text = pending+" · "+text
                span = None
            else:
                span = tuple(day(year, s) for s in RANGE.fullmatch(pending).groups())
            require(current and MEETING.fullmatch(text), f"date without matching clock {key} L{n}")
            block = meeting(year, text, n, span)
            del block["time12"]
            current["meetings"].append({**block, "date_line": date_line})
            pending = date_line = None
        elif text.startswith("subject="):
            subjects.append(text[8:])
            current = code = None
        elif re.fullmatch(r"[A-Z]{2,5} [1-4]\d{3}", text):
            require(subjects and text.split()[0] == subjects[-1], "outside subject")
            courses.append(text)
            current = None
            code, course_line = text, n
        elif re.fullmatch(r"\d{5}", text):
            require(code is not None, "orphan class")
            current = {"source": key, "class_id": text, "term": term, "course": code, "course_line": course_line,
                       "line": n, "meetings": []}
            out.append(current)
        elif re.fullmatch(r"\d{3}", text):
            require(current and "section" not in current, "section code mismatch")
            current["section"] = text
        elif m := COMPONENT.fullmatch(text):
            component = m[1]
            require(code and (component in COMPONENTS or component == "Independent Study"), "orphan or new component")
            if current is None or "component" in current:
                # Input must suppress the complete ID/meeting record of independent and untimed activities.
                current = None
                counts[(code, component)] += 1
            else:
                require(component in COMPONENTS and "section" in current, "individual or unlabeled class")
                current.update(component=component, units=float(m[2]) if "." in m[2] else int(m[2]))
        elif m := CAPACITY.fullmatch(text):
            require(current and "component" in current and "capacity" not in current, "class capacity")
            current.update(capacity=int(m[1]), capacity_line=n,
                           combined_capacity=int(m[2]) if m[2] else None)
        elif RANGE.fullmatch(text) or re.fullmatch(DAY, text):
            require(current and "capacity" in current, "date outside class")
            pending, date_line = text, n
        elif text == "mode=TBD":
            # An isolated marker can refer to a field other than the timetable. Never infer a time from it.
            require(current and "capacity" in current, "unexpected blank marker")
        else:
            raise ValueError(f"unexpected field at {key} L{n}")
    require(pending is None and tuple(subjects) == GROUPS[group], "incomplete schedule")
    require(all(x["meetings"] for x in out), "no time printed")
    require(set(courses) == {r["course"] for r in out} | {c for c, _ in counts}, "heading with missing sections")
    require(len({r["class_id"] for r in out}) == len(out), "duplicated class number")
    others = [{"course": code_, "component": part, "count": n,
               "reason": "independent" if part == "Independent Study" else "no_clock"}
              for (code_, part), n in sorted(counts.items())]
    meta = {"key": key, "url": URLS[key], "term": term, "group": group, "subjects": subjects,
            "reviewed_scope": status, "checked_through": end, "headings": len(courses),
            "print_title_line": rows[0][0], "other_components": others, "raw_sha256": None,
            "projection_digest": digest(packed(evidence).encode("utf-8"))}
    return out, meta


def load(folder):
    data = {}
    for path in sorted(Path(folder).glob("*.jsonl")):
        with path.open(encoding="utf-8") as fh:
            for line in fh:
                key, doc = json.loads(line)
                require(key in URLS and key not in data, "duplicate or unexpected page")
                data[key] = doc
    require(data.keys() == URLS.keys(), "expected both terms × thirteen public groups")
    for key in URLS:
        yield parse(key, data[key])
