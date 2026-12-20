"""Redacted 2026 department tables. Only code fields, labels, times and policy tags."""
from __future__ import annotations

from argparse import ArgumentParser
from datetime import date, datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
from time import sleep
from urllib.request import Request, urlopen

URLS = {
    "ucsd.edu": {
        "fall": "https://cse.ucsd.edu/undergraduate/fall-2026-undergraduate-course-updates",
        "majors": "https://cse.ucsd.edu/undergraduate/courses/prerequisites-cse-undergraduate-classes",
    },
    "northwestern.edu": {
        "fall": "https://statistics.northwestern.edu/courses/2026-2027-course-schedule.html",
    },
    "nyu.edu": {
        "fall": "https://cs.nyu.edu/dynamic/courses/schedule/?level=UA&semester=fall_2026",
    },
}
SD_PRIORITY = ["CSE-BS-001", "CSE-BS-002", "CSE-BS-003", "CSE-BS-004", "ECE-BS-001"]
SD_NO_HOLD = ["CSE-012", "CSE-020", "CSE-021", "CSE-030", "CSE-101"]


def _text(node):
    return " ".join(node.get_text(" ", strip=True).split())


def _times(raw):
    """Only an end AM/PM is printed. Accept a unique daytime interval under six hours."""
    if raw == "-":
        return None
    m = re.fullmatch(r"([MTWRFSh]+) (\d{1,2})(?::(\d\d))?-(\d{1,2}):(\d\d)(am|pm)", raw, re.I)
    if not m:
        raise ValueError("Unrecognized class time")
    days = m[1].replace("Th", "R")
    finish = int(m[4]) % 12 * 60 + int(m[5]) + (720 if m[6].lower() == "pm" else 0)
    candidates = [int(m[2]) % 12 * 60 + int(m[3] or 0) + offset for offset in (0, 720)]
    choices = [n for n in candidates if 0 < finish - n < 360]
    if len(choices) != 1:
        raise ValueError("Ambiguous time label")
    return [days, *[f"{n // 60:02}:{n % 60:02}" for n in (choices[0], finish)]]


def _prereqs(text):
    """Only pure ANDs of OR clauses. Any prose, exclusions or unusual syntax stays open."""
    if text == "None":
        return []
    clauses = []
    for part in text.split(" and "):
        if part.startswith("(") and part.endswith(")"):
            part = part[1:-1]
        options = part.split(" or ")
        if not all(re.fullmatch(r"[A-Z]{2,8}-\d+[A-Z]*", code) for code in options):
            return None
        clauses.append(options)
    return clauses


def sd(pages):
    table = {}
    for tr in pages["majors"].select("tr"):
        cells = tr.find_all("td", recursive=False)
        if len(cells) == 3:
            table[_text(cells[0])] = _text(cells[2])
    text = _text(pages["fall"])
    if not all(s in text for s in ("CSE-008A CSE-011 CSE-029 CSE-100",
                                   "CSE-012, CSE-020, CSE-021, CSE-030, and CSE-101",
                                   "September 13 at 8:00 PM", "September 16 at 11:59 PM",
                                   "ECE-BS-001", "September 21st, 2026")):
        raise ValueError("Verify enrollment-window wording")
    raw = [t.find_all("td", recursive=False) for t in pages["fall"].select("tr")]
    header, *records = [row for row in raw if len(row) == 6]
    if [_text(c) for c in header] != ["Course", "Instructor", "Display Code", "Enrollment Limit",
                                    "Prerequisite(s)", "Notes"]:
        raise ValueError("Unexpected CSE table")
    for row in records:
        title = _text(row[0]).split(":", 1)[0]
        m = re.fullmatch(r"([*▲◇ ]*)(CSE-\d+[A-Z]*)", title)
        if not m:
            raise ValueError("Unexpected course identifier")
        marks, course = m.groups()
        section = _text(row[2])
        limit = int(_text(row[3]))
        note, prerequisite = _text(row[5]), _text(row[4])
        major_codes = None
        if "*" in marks:
            if "restrict" not in table[course].lower():
                raise ValueError(f"Missing major restrictions for {course}")
            major_codes = sorted(set(re.findall(r"[A-Z]{2,6}-BS-\d{3}", table[course])))
            if not major_codes:
                raise ValueError(f"Unresolved authorized majors for {course}")
        if course == "CSE-087" and "Restricted to first-year academic standing" not in prerequisite:
            raise ValueError("Recheck academic standing")
        priority = "◇" in marks
        if priority != (course in {"CSE-008A", "CSE-011", "CSE-029", "CSE-100"}):
            raise ValueError("Priority markers do not agree")
        yield dict(course=course, section=None if section == "TBA" else section,
                   audience="UG", slots=[], term_limit=limit,
                   limit_review=limit == 9999, section_max=None if limit == 9999 else limit,
                   declared_programs=major_codes, coscheduled="▲" in marks,
                   priority_programs=SD_PRIORITY if priority else None,
                   reservation="major_priority" if priority else
                   "no_major_reservation" if course in SD_NO_HOLD else None,
                   priority_waitlist_by="2026-09-13T20:00" if priority else None,
                   priority_book_by="2026-09-16T23:59" if priority else None,
                   release_state="stated_all_released" if note.rstrip(".") == "All seats released for enrollment"
                   else "initial_allotment" if "initial seats" in note else "other_review",
                   first_year_standing=course == "CSE-087",
                   approval_flag=bool(re.search(r"\b(approval|consent|stamp)\b", prerequisite, re.I)),
                   credit_notice=bool(re.search(r"credit.{0,14}(?:both|only)|only.{0,20}credit|"
                                                r"not receive credit|credit may not", prerequisite, re.I)),
                   prerequisite_clauses=_prereqs(prerequisite))


def nw(pages):
    page = pages["fall"]
    table = page.select_one("table")
    if (_text(table.find_previous(["h3", "h2"])) != "Fall 2026" or
            "All seats in these courses for 2026-2027 are assigned" not in _text(page)):
        raise ValueError("Check quarter and enrollment status")
    rows = table.select("tr")
    if [_text(t) for t in rows[0].select("td,th")] != [
            "Course Number", "Course Name", "Instructor", "Day/Time", "Enrollment Info"]:
        raise ValueError("Unexpected Statistics table")
    for row in rows[1:]:
        cells = row.select("td")
        code, time, info = (_text(cells[i]) for i in (0, 3, 4))
        match = re.fullmatch(r"(\d{3}-\d)(?:-(\d+))?(/MATH 235)?(?: \((UG/G|UG|G)\))?", code)
        if not match:
            raise ValueError("Review STAT code")
        stem, section, alt, level = match.groups()
        course = "STAT " + stem
        meeting, *discussion = time.split(", Dis ")
        incomplete = "See CAESAR" in meeting
        slots = [_times(meeting.split(" See CAESAR")[0]), *[_times(t) for t in discussion]]
        restrictions = re.findall(r"RE-RPSE|RE-DSM\+ST|RE-DSM|RE-IP|PRS-Stat|PRS-DSM|\bRE\b", info)
        programs = None
        if "RE-DSM" in restrictions:
            programs = ["Data Science major"]
        elif "RE-DSM+ST" in restrictions:
            programs = ["Data Science major", "Statistics major", "Statistics minor"]
        elif "RE-RPSE" in restrictions:
            if stem not in {"301-1", "303-1", "302-0"}:
                raise ValueError("Unknown department allocation")
            programs = ["Data Science major", "Data Science minor", "Statistics major",
                        "Ad Hoc Masters Applied Statistics"]
            if stem == "302-0":
                programs.extend(["PhD in Statistics", "MS in Statistics"])
        yield dict(course=course, section=section, audience=level, slots=slots, rules=restrictions,
                   secondary_code="MATH 235" if alt else None, discussion_pending=incomplete,
                   declared_programs=programs, approval_flag="RE-IP" in restrictions,
                   preassigned="RE-RPSE" in restrictions, department_check="RE" in restrictions)


def ny(pages):
    page = pages["fall"]
    if not re.search(r"fall\s+2026", _text(page), re.I):
        raise ValueError("Verify semester")
    for li in page.select("ul.schedule-listing li.row"):
        cells = li.select(":scope > div > span")
        if len(cells) not in (6, 7):
            raise ValueError("Unexpected CS listing")
        key = _text(cells[0]).replace("\u200b", "")
        match = re.fullmatch(r"(CSCI-UA\.\d+)-(\d+)(?: (MATH-UA\.\d+))? \((\d+)\)", key)
        if not match:
            raise ValueError("Unrecognized CSCI identity")
        course, section, extra, ref = match.groups()
        kind = "recitation" if "recitation" in _text(cells[1]).lower() else None
        slot = _times(_text(cells[3]))
        place = _text(cells[4])
        online = place.lower().startswith("online")
        location = None if not place or online else place
        note = _text(cells[5]) if len(cells) == 7 else ""
        link = re.search(r"(recitation for|Required Lecture is|Required Recitation is) Section (\d+)",
                         note, re.I)
        if note and not link:
            raise ValueError("Review linked component")
        if link:
            target = link[2].zfill(3)
            relation = {"recitation for": "recitation_for", "required lecture is": "requires_lecture",
                        "required recitation is": "requires_recitation"}[link[1].lower()]
        else:
            target = relation = None
        yield dict(course=course, section=section, ref=ref, secondary_code=extra, audience="UG",
                   slots=[slot] if slot else [], type=kind, location=location, online_label=online,
                   relation=relation, linked_section=target,
                   golocal_mentioned="Shanghai GoLocal" in note)


def fetch(school, destination, version):
    from bs4 import BeautifulSoup
    path = destination / (school + ".json")
    if path.exists():
        raise ValueError("Select a new destination to preserve old snapshots")
    sources, pages = {}, {}
    for key, url in URLS[school].items():
        sleep(1.2)
        with urlopen(Request(url, headers={"User-Agent": "University timetable research/1.0"}),
                     timeout=25) as resp:
            raw = resp.read()
        pages[key] = BeautifulSoup(raw, "html.parser")
        sources[key] = {"url": url, "sha256": sha256(raw).hexdigest(),
                        "retrieved": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    fn = {"ucsd.edu": sd, "northwestern.edu": nw, "nyu.edu": ny}[school]
    records = list(fn(pages))
    result = dict(school_id=school, term="2026-fall", version=version, sources=sources, rows=records)
    data = json.dumps(result, ensure_ascii=False, indent=2)
    if not records or "@" in data or len(data.encode()) > 750 * 1024:
        raise ValueError("Unexpected data in department extract")
    destination.mkdir(exist_ok=True, parents=True)
    path.write_text(data + "\n", encoding="utf8", newline="\n")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("school", choices=URLS)
    parser.add_argument("--dest", type=Path, required=True)
    parser.add_argument("--version", type=date.fromisoformat, required=True)
    args = parser.parse_args()
    fetch(args.school, args.dest, args.version.isoformat())
