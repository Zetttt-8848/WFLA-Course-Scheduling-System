"""Optional direct check of public class tables only, without requesting the API or ancillary services."""

from __future__ import annotations

from collections import Counter
from datetime import datetime
from html.parser import HTMLParser
import re
from urllib.robotparser import RobotFileParser

from ..atlanta_honors.fetch import AGENT, download
from ..relocations.review import require

BASE = "https://courses.illinois.edu"
PREFIX = BASE + "/schedule/2026/fall/"


class Tables(HTMLParser):
    """Discard room and instructor columns before constructing any row."""

    def __init__(self):
        super().__init__()
        self.rows = []
        self.row = self.col = None

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.row = []
        if tag == "td" and self.row is not None:
            self.col = []
        if tag == "br" and self.col is not None:
            self.col.append(" ")

    def handle_data(self, text):
        if self.col is not None and len(self.row) in {3, 4, 5, 6, 7, 10}:
            self.col.append(text)

    def handle_endtag(self, tag):
        if tag == "td" and self.col is not None:
            self.row.append(" ".join("".join(self.col).split()))
            self.col = None
        if tag == "tr" and self.row is not None:
            if self.row:
                self.rows.append(self.row)
            self.row = None


TYPES = {"Lecture": "lec", "Discussion/Recitation": "dis", "Online Discussion": "dis_online",
         "Online Lecture": "lec_online", "Lecture-Discussion": "lcd", "Online": "lcd_online",
         "Laboratory-Discussion": "lab"}


def flags(notes):
    result = []
    for name, text in (("avoid_cs", "Not intended for CS "),
                       ("avoid_grainger", "Not intended for Grainger Engineering"),
                       ("merit", "Merit Program students"), ("first", "Restricted to First Time Freshman"),
                       ("math199_22231", "Must enroll concurrently in MATH 199 22231"),
                       ("placement", "Placement Exam"), ("esl", "ESL-placed"),
                       ("spring", "Rhetoric Spring"), ("llc", "LLC students")):
        if text in notes:
            result.append(name)
    if re.search(r"Restricted to [^.]*Computer Science(?: or| major)", notes):
        result.append("cs_mentioned")
    if re.search(r"Restricted to (Business LLC|University Residence)", notes):
        result.append("housing")
    return "-".join(sorted(result))


def profile(course, row):
    require(len(row) == 11, "Review public table layout")
    ref, kind, section, hours, days = row[3:8]
    notes = row[10]
    if course == "ENG/100" and "Restricted to Computer Science major(s)." not in notes:
        return None
    require(re.fullmatch(r"\d{5}", ref) and "08/24/26-12/09/26" in notes, "Check term or course key")
    if course == "CS/124" and "Wilbur Wright" in notes:
        return "external", "", "", "", "external", "", ""
    kind = TYPES[kind.replace("/ ", "/")]
    if hours == "ARRANGED":
        require(kind == "lec_online" and "asynchronously" in notes, "Unknown arranged meeting")
        clock = hours
    else:
        clock = "-".join(datetime.strptime(k.strip(), "%I:%M%p").strftime("%H:%M") for k in hours.split("-"))
    join = kind == "lec"
    return (kind, section[0] if course.startswith("MATH/") else "", days, clock, flags(notes),
            ref if join else "", section if join else "")


def counts(course, raw):
    table = Tables()
    table.feed(raw.decode("utf8"))
    table.close()
    require(table.rows and len(table.rows) == len({r[3] for r in table.rows}), "Repeated or missing CRN")
    return Counter(k for r in table.rows if (k := profile(course, r)) is not None)


def replay():
    from .review import load
    courses, _, _ = load()
    rules = RobotFileParser()
    rules.parse(download(BASE + "/robots.txt", 6, "text/plain").decode("utf8").splitlines())
    rate = rules.request_rate(AGENT)
    delay = max(6, 1 + (rules.crawl_delay(AGENT) or 0), 1 + rate.seconds if rate else 0)
    for key, rows in courses["profiles"].items():
        url = PREFIX + key
        require(rules.can_fetch(AGENT, url), "Review access policy for class table")
        expected = Counter({tuple(r[:-1]): r[-1] for r in rows})
        actual = counts(key, download(url, delay, "text/html"))
        require(actual == expected, "Review changed public classes for " + key)
        print(key, actual.total(), flush=True)


if __name__ == "__main__":
    replay()
