"""Conservative reader for the published OSCAR course list. Discard personnel columns."""

from __future__ import annotations

from datetime import datetime
from html import unescape
from pathlib import Path
import re

from ...policies.atlanta import BUILDING_CODES, meetings, metadata
from ..relocations.review import digest, read, require

HERE = Path(__file__).resolve().parent
DESIGN = "846df41d7cc2ab0d84bae781336eafb8f78c3c820f403960fdd155c558b06bbd"
BASE = "https://oscar.gatech.edu"
PATH = "/bprod/bwckctlg.p_disp_listcrse"
CAMPUS = {
    "Georgia Tech-Atlanta * Campus": "atlanta", "Video Campus": "video",
    "GT Lorraine-Undergrad Programs Campus": "lorraine_ug",
    "Georgia Tech Studies Abroad Campus": "study_abroad",
    "Georgia Tech-Europe Campus": "europe", "Georgia Tech Professional Ed Campus": "professional",
}
KINDS = {"Lecture": "lecture", "Studio": "studio", "Seminar": "seminar", "Laboratory": "lab",
         "Independent Study": "independent", "Recitation": "recitation", "Research": "research",
         "Internship": "internship", "Directed Study": "directed"}
BUILDINGS = {**BUILDING_CODES, "Scheller College of Business": "172", "Clough Commons": "166",
             "Engineering Science and Mechanics": "041", "D. M. Smith": "024", "Skiles Classroom": "002",
             "West Architecture Building": "075", "College of Computing Building": "050"}
NOTE_KEYS = {
    "phase_1_math": r"during phase I of registration.{0,100}4 credit hours",
    "barcelona": r"Barcelona",
    "prior_lorraine": r"GT[- ]Lorraine Fall 2020",
    "reservation_language": r"\b(?:reserved|reservation|set-aside)\b",
    "seat_language": r"\b(?:seats?|capacity|waitlist)\b",
    "restriction_language": r"\b(?:restricted|restrictions?|permit|permission)\b",
    "graduate_only_language": r"\bgraduate students? only\b|\bonly (?:for )?graduate students?\b",
    "undergraduate_only_language": r"\bundergraduate students? only\b|\bonly (?:for )?undergraduate students?\b",
}
EXTENDED = {
    "phase_math": r"\bduring phase I\b.{0,110}at most 4 credit hours",
    "phase_release": r"lifted after all time tickets are open in phase II",
    "phase_exception": r"\bexception is the combination 1551 and 1554",
    "explore": r"reserved for Explore\b",
    "honors_only": r"restricted to Honors Program students only\b",
    "distance_hs": r"reserved for high school students",
    "major_phase": r"(?=.*\bmajor\w*\b)(?=.*\bphase I\b)",
    "grad_label": r"\b(?:grad(?:uate)?s?(?: students?)? only|only (?:for )?graduate students?)\b",
    "ug_label": r"\b(?:undergrad(?:uate)?s?(?: students?)? only|only (?:for )?undergraduate students?)\b",
    "grad_redirect": r"\b(?:grad(?:uate)?s?(?: students?)?) (?:must|should) register for\b",
    "ug_redirect": r"\b(?:undergrad(?:uate)?s?(?: students?)?) (?:must|should) register for\b",
    "quiz_or_exam": r"\b(?:exam(?:ination)?s?|quiz(?:zes)?)\b",
    "nonweekly": r"\b(?:class will not meet|do(?:es)? not meet|not every|will not meet every)\b",
}
COURSE_SET = ("1113", "1550", "1551", "1552", "1553", "1554", "1555", "1564", "1711",
              "1712", "2550", "2551", "2552", "2561", "2562")


def spec():
    d = read(HERE / "design.json")
    require(digest(d) == DESIGN and digest(metadata()) == d["reference"], "Review the roster and window")
    return d


def frozen():
    return [r for r in meetings() if r["ug_catalog_listed"]]


def courses():
    return sorted({r["course"].split()[-1] for r in frozen()})


def url(number):
    require(re.fullmatch(r"[0-9]{4}", number), "Expected printed MATH number")
    return f"{BASE}{PATH}?crse_in={number}&schd_in=%25&subj_in=MATH&term_in=202608"


def _text(s):
    return " ".join(unescape(re.sub(r"<[^>]*>", " ", s)).split())


def _date(token):
    # Never depend on the reader's English locale.
    month, day, year = token.replace(",", "").split()
    pos = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split().index(month) + 1
    return datetime(int(year), pos, int(day)).date().isoformat()


def _range(text, sep):
    if text in ("", "TBA", "No dates available"):
        return None
    a, b = text.split(sep)
    start, end = _date(a), _date(b)
    require("2025-01-01" <= start <= end < "2028-01-01", "Dates out of scope")
    return [start, end]


def _clock(token):
    match = re.fullmatch(r"([0-9]{1,2}):([0-9]{2}) (am|pm)", token.lower())
    require(match and 1 <= int(match[1]) <= 12 and 0 <= int(match[2]) < 60, "Unknown time format")
    hour = int(match[1]) % 12 + 12 * (match[3] == "pm")
    return f"{hour:02d}:{match[2]}"


def _location(label):
    if label in ("", "TBA"):
        return None
    for building, key in BUILDINGS.items():
        if label.startswith(building + " "):
            room = label[len(building) + 1:]
            if re.fullmatch(r"[*A-Z0-9-]{1,12}", room):
                return key + "|" + room
    return "other"


def _times(section, extended=False):
    times = []
    for row in re.findall(r"<tr\b[^>]*>(.*?)</tr>", section, flags=re.I | re.S):
        cells = re.findall(r"<td\b[^>]*>(.*?)</td>", row, re.I | re.S)
        if not cells:
            continue
        require(len(cells) >= 6, "Unexpected meeting table width")
        # Never collect instructor data. Read only type, time, days, place, range and schedule type.
        _, clock, days, room, span, role = (_text(t) for t in cells[:6])
        slot = None
        if clock not in ("", "TBA"):
            a, b = clock.split(" - ")
            slot = [_clock(a), _clock(b)]
            require(slot[0] < slot[1], "Unordered meeting times")
        require(re.fullmatch("[MTWRFSU]{0,7}", days or "") is not None, "Unexpected weekday label")
        kind = role.rstrip("*").strip()
        times.append(dict(days=days or None, slot=slot, place=_location(room), dates=_range(span, " - "),
                          kind="common_exam" if extended and kind == "Common Exam"
                          else KINDS.get(kind, "other")))
    return times


def _field(lines, prefix):
    found = [line[len(prefix):].strip() for line in lines if line.startswith(prefix)]
    require(len(found) <= 1, "Duplicated list field")
    return found[0] if found else ""


def parse(html, number, extended=False):
    require("Class Schedule Listing" in html and "Fall 2026" in html and "Sections Found" in html,
            "Check the public listing or term")
    blocks = re.split(r'<th CLASS="ddtitle" scope="colgroup"\s*>', html, flags=re.I)[1:]
    require(len(blocks) > 0 and len(blocks) == html.count("bwckschd.p_disp_detail_sched?"),
            "Incomplete section list")
    rows = {}
    for block in blocks:
        header = block.split("</th>", 1)[0]
        m = re.search(r" - (\d{5}) - MATH (\d{4}) - ([A-Za-z0-9]{1,8})$", _text(header))
        require(m and m[2] == number and m[1] not in rows, "Wrong course, duplicate CRN or unknown section")
        crn, _, section = m.groups()
        require(f"term_in=202608&crn_in={crn}" in unescape(header), "Link and ID disagree")
        parts = re.split(r"<table\b[^>]*>", block, maxsplit=1, flags=re.I)
        head, table = parts[0], parts[-1] if len(parts) == 2 else ""
        table = re.split(r"</table>", table, maxsplit=1, flags=re.I)[0]
        lines = [_text(line) for line in head.splitlines()]
        require(_field(lines, "Associated Term:") == "Fall 2026", "Wrong associated term")
        campus = [v for v in lines if v.endswith(" Campus")]
        roles = [v.removesuffix(" Schedule Type").rstrip("*").strip()
                 for v in lines if v.endswith(" Schedule Type")]
        require(len(campus) == len(roles) == 1, "Missing campus or schedule type")
        levels = _field(lines, "Levels:").split(", ")
        attr = _field(lines, "Attributes:").split(", ")
        notes = _text(head).split("Associated Term:", 1)[0]
        staff_free = {
            "section": section, "campus": CAMPUS.get(campus[0], "other"),
            "kind": KINDS.get(roles[0], "other"),
            "levels": sorted(tag for tag, name in (("ug", "Undergraduate Semester"), ("grad", "Graduate Semester"))
                             if name in levels),
            "registration": _range(_field(lines, "Registration Dates:"), " to "),
            "honors": "Honors Program" in attr,
            "abroad": "Study Abroad" in attr,
            "flags": sorted(k for k, regex in NOTE_KEYS.items() if re.search(regex, notes, flags=re.I)),
            "meetings": _times(table, extended) if table else [],
        }
        if extended:
            note = _text(head.split("</th>", 1)[-1]).split("Associated Term:", 1)[0].split("Course Info:", 1)[0]
            labels = sorted(k for k, pattern in EXTENDED.items() if re.search(pattern, note, re.I))
            if tuple(re.findall(r"\d{4}", note))[:len(COURSE_SET)] == COURSE_SET:
                labels.append("same_course_set")
            units = [v.removesuffix(" Credits") for v in lines if re.fullmatch(r"\d{1,2}\.\d{3} Credits", v)]
            require(len(units) <= 1, "Ambiguous credit field")
            staff_free.update(note_labels=sorted(labels), credits=units[0] if units else None)
        require("Scheduled Meeting Times" not in block or
                ("Scheduled Meeting Times" in table and (staff_free["meetings"] or
                 (not re.search(r"<td\b", table, re.I) and "Date Range" in table))),
                "Omitted meeting table")
        rows[crn] = staff_free
    return rows
