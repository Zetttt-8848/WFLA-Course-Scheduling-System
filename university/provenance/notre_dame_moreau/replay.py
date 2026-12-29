"""Optional public replay. Read only frozen advising, calendar, program and handbook pages.

Validate visible section rows, campus restrictions, dated registration options and PDF clauses.
No registration system or person-level data is used. PyMuPDF is needed for the PDFs.
"""

from __future__ import annotations

import argparse
from datetime import date
from hashlib import sha256
from html.parser import HTMLParser
import re
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser

from ..atlanta_honors.fetch import AGENT, download
from .review import load, require
from .supplement import aggregate, calendar_template, supplemental
from .pilot import pilot_data, listed


class Visible(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hidden = 0
        self.text = []

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style", "noscript", "template", "svg"}:
            self.hidden += 1
        elif tag in {"p", "li", "br", "tr", "td", "div", "h1", "h2", "h3", "h4", "h5", "h6"}:
            self.text.append(" ")

    def handle_endtag(self, tag):
        if tag in {"script", "style", "noscript", "template", "svg"}:
            self.hidden -= 1
        elif tag in {"p", "li", "tr", "td", "div", "h1", "h2", "h3", "h4", "h5", "h6"}:
            self.text.append(" ")

    def handle_data(self, data):
        if not self.hidden:
            self.text.append(data)


def normalize(text):
    return " ".join(text.replace("–", "-").replace("’", "'").split())


def visible(raw):
    parser = Visible()
    parser.feed(raw.decode("utf8"))
    parser.close()
    return normalize("".join(parser.text))


def convert(clock, meridian):
    match = re.fullmatch(r"(\d{1,2})(?::(\d\d))?([ap])?m?", clock)
    require(match, "Review clock")
    hour, minute, ap = match.groups()
    h, m = int(hour), int(minute or 0)
    require(1 <= h <= 12 and 0 <= m < 60 and (ap or meridian) in ("a", "p"), "Review meridian")
    return 60 * (h % 12 + 12 * ((ap or meridian) == "p")) + m


def parse_span(raw, duration=None):
    left, dash, right = raw.replace(" ", "").partition("-")
    start = convert(left, right.rstrip("m")[-1:] or None)
    end = convert(right, None) if dash else (start + duration if duration else None)
    require(end is None or start < end < 1440, "Review same-day event")
    return [None if t is None else f"{t//60:02}:{t%60:02}" for t in (start, end)]


def sections(text):
    chunks = re.split(r"\b(North|God|East|South|West) Quad Neighborhood\b", text)
    result = []
    for title, body in zip(chunks[1::2], chunks[2::2]):
        tag = re.search(r"Pre-assigned NOVO Corequisite: MOR 10000 (\d+)", body)
        heading = re.search(r"MOR 10101-XX Sections (\d+)-(\d+)", body)
        require(tag and heading, "Review corequisite label")
        halls = body[:tag.start()].strip().split(", ")
        rows = re.findall(r"MOR 10101-(\d+), (M|T|W|Th|F) (\d[\d:apm]*-\d[\d:apm]*)", body)
        result.append(dict(quad=title, tag=tag[1], heading=list(map(int, heading.groups())),
                           members=[hall.removeprefix("and ") for hall in halls],
                           rows=[[int(i), "R" if day == "Th" else day, *parse_span(t)] for i, day, t in rows]))
    return result


def dates(text, number):
    pattern = (r"([A-Za-z]+day), (Sept|Oct|Nov)\.? (\d{1,2})\s*\|\s*"
               r"(\d[\d:ap]*(?: *- *\d[\d:ap]*)?)")
    rows = []
    for weekday, month, day, raw in re.findall(pattern, text):
        d = date(2026, {"Sept": 9, "Oct": 10, "Nov": 11}[month], int(day))
        require(weekday == ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday",
                            "Saturday", "Sunday")[d.weekday()], "Review calendar weekday")
        rows.append([d.isoformat(), *parse_span(raw, 60 if number == 17 else None)])
    return rows


def limits(text, number):
    found = re.findall(r"Registration is limited to (\d+) (first-year students|students|attendees)"
                       r"( per (?:event|performance))?\.", text)
    if not found:
        require((number == 1 and "Registration is not required" in text) or
                (number == 18 and "capacity varies according to date and time" in text),
                "Review missing or changed event limits")
        return None, None, "no_registration" if number == 1 else "varies"
    (n, population, each), = found
    return (int(n), re.sub("[- ]", "_", population),
            "per_slot" if each else "unspecified_two_dates" if number == 13 else "single")


def check_event(text, item):
    i = item["number"]
    require(limits(text, i) == (item["limit"], item["unit"], item["basis"]), f"Review limit {i}")
    require(dates(text, i) == item["clock_rows"], f"Review event times {i}")
    snippets = {
        1: ("September 24", "unavoidable schedule conflict"),
        3: ("Sept 7- 29",),
        8: ("including students, MPLs, and faculty",),
        13: ("assignment for the called life lab",),
        14: ("two co-curricular events", "24-hour retreat", "October 2", "October 3"),
        17: ("15 minutes before", "performances are 60 minutes"),
        18: ("90 minutes", "and the called life lab", "20-minute walk"),
        20: ("30 minutes before",),
        21: ("Nov 1-15", "except Saturdays", "50 minutes"),
        25: ("every 20 minutes", "three restorative activities", "7:00 p.m."),
    }
    require(all(key.casefold() in text.casefold() for key in snippets.get(i, ())), f"Review rule {i}")
    return len(item["clock_rows"])


def replay(keys=()):
    x = load()
    extra = supplemental()
    # The archived venue listing is only available through an index. It stays outside
    # the Moreau-only activity totals and is never silently passed by live replay.
    jobs = dict(x["sources"])
    jobs.update({k:url for k,url in extra["sources"].items() if k != "theatre_listing"})
    pilot = pilot_data()
    jobs.update(pilot=pilot["source"], capstone=pilot["about"])
    jobs.update({str(e["number"]): e["source"] for e in x["options"]})
    require(set(keys) <= set(jobs), "Supply a known source key or event number")
    rules = {}
    total = 0
    for key, url in jobs.items():
        if keys and key not in keys:
            continue
        host = urlsplit(url).netloc
        if host not in rules:
            robots = RobotFileParser()
            robots.parse(download("https://" + host + "/robots.txt", 6, "text/plain").decode("utf8").splitlines())
            rules[host] = robots
        robots = rules[host]
        require(robots.can_fetch(AGENT, url), "Review access policy")
        rate = robots.request_rate(AGENT)
        delay = max(6, 1 + (robots.crawl_delay(AGENT) or 0), rate.seconds + 1 if rate else 0)
        pdf = key in {"code", "syllabus"}
        raw = download(url, delay, "application/pdf" if pdf else "text/html")
        if pdf:
            import pymupdf

            with pymupdf.open(stream=raw, filetype="pdf") as document:
                require(not document.needs_pass, "Review document")
                pages = [normalize(page.get_text("text")) for page in document]
            require(len(pages) == extra["pdf"][key]["pages"] and
                    sha256(raw).hexdigest() == extra["pdf"][key]["sha256"],
                    "Review revised PDF before accepting a new digest")
            if key == "code":
                require("degree-seeking transfer students are exempt" in pages[3]
                        and "not exempt from the one-credit Moreau Senior Capstone" in pages[3]
                        and "formal cooperative program agreement" in pages[4]
                        and "no less than 61 credit hours" in pages[4]
                        and "last two semesters" in pages[4],
                        "Review transfer rule")
            else:
                spans = ("Aug 24-28", "Aug 31-Sept 4", "Sept 7-11", "Sept 14-18", "Sept 21-25",
                         "Sept 28-Oct 2", "Oct 5-9", "Oct 12-16", "Oct 26-30", "Nov 2-6", "Nov 9-13")
                require(all(span in " ".join(pages[:2]) for span in spans), "Review session dates")
                require("one week after your final class session" in pages[2] and
                        "Spring 2029" in pages[2] and
                        "attend every class session" in pages[3], "Review letter or attendance")
            print(key, len(pages), sha256(raw).hexdigest(), flush=True)
            continue
        text = visible(raw)
        if key in {"staff_list", "1"}:
            from bs4 import BeautifulSoup

            # The public directory is inspected in memory only. No identities,
            # profile links or person-level title strings are saved or printed.
            parsed = BeautifulSoup(raw, "html.parser")
            if key == "staff_list":
                require(all(extra["teaching"][k]==v for k,v in aggregate(parsed).items()),
                        "Review directory card counts")
                print(key, "OK", flush=True)
                continue
            anchor = extra["extra_activity_evidence"]["event_1"]
            require(calendar_template(parsed)==([anchor["template_dates"]],None),
                    "Review signature date or timezone")
            require("Commencement in 2030" in text,"Check commencement reference")
        if key.isdigit():
            count = check_event(text, x["options"][int(key) - 1])
            total += count
            print(key, count, flush=True)
            continue
        if key == "advising":
            require(sections(text) == x["groups"], "Review published heading, group and section rows")
        if key == "pilot":
            require(listed(text)==[(s,c) for s,c,_ in pilot["rows"]], "Check pilot listings")
            require(text.count("but is open to all") == 2 and text.count("Enrollment is open to all") == 2,
                    "Review pilot preferences and permissions")
        snippets = {
            "advising": ["Fall 2026", "75 minutes", "11 total class sessions",
                         "approximately 19 students", "MOR 10000 is not a course",
                         "added periodically", "contact your academic advisor"],
            "core": ["MOR 10101", "fall semester of their first year", "either order",
                     "WR 13100", "WR 13200", "WR 13300", "WR 13500", "10-12 hours",
                     "WRIT attribute", "does not have to be taken in the first year"],
            "program": ["129-member", "around 20 students"],
            "history": ["Fall 2025", "MOR 10102"],
            "neighborhoods": ["all first-year students", "five"],
            "faculty": ["teach one section", "Fall 2027"],
            "handbook": ["Undergraduate Academic Code", "effective July 1, 2025"],
            "events": ["3 co-curricular events", "before September 30"],
            "labs": ["Session 5", "Session 10"],
            "calendar": ["Labor Day", "classes are in session", "Oct. 17-25", "Aug. 31",
                         "Last date for all class changes"],
            "gateway": ["two semesters of the one-credit Moreau First Year Experience"],
            "leadership": ["one section of MOR 10101", "ten minutes early",
                           "at least three co-curricular", "Fall 2027"],
            "retreat_listing": ["8:00 am", "11:59 pm", "24-hour"],
            "theatre_follow_up": ["October 29", "sold-out show"],
            "capstone": ["all graduating seniors in spring 2029"],
            "pilot": ["20 voluntary", "spring 2027", "class of 2029", "nearly 30",
                      "Mendoza College of Business", "College of Science", "Rome", "Italian",
                      "special application", "Sorin Fellows", "Galvin Scholars", "previously served",
                      "at least 5 semesters", "current or former residents", "special approval"],
        }
        require(all(k.lower() in text.lower() for k in snippets[key]), f"Review {key}")
        print(key, "OK", flush=True)
    return total


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("keys", nargs="*")
    print("Event date rows verified", replay(p.parse_args().keys))
