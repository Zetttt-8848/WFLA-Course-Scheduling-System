"""Optional read-only check of the published fall exceptions. Never saves HTML."""
from datetime import date
import json
import re
from urllib.robotparser import RobotFileParser

from . import _clock, usc, usc_focus

SITE = "https://arr.usc.edu"
URL = SITE + "/final-exam-schedule/"
SUBJECT = {"Accounting": "ACCT", "Mathematics": "MATH", "Physics": "PHYS",
           "Business Administration": "BUAD", "Chemistry": "CHEM", "Computer Science": "CSCI",
           "East Asian Languages and Cultures": "EALC", "BUAD": "BUAD", "DSO": "DSO",
           "Electrical Engineering": "EE", "German": "GERM", "French": "FREN",
           "Italian": "ITAL", "Spanish": "SPAN", "Biological Sciences": "BISC"}
WEEKDAY = "Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split()


def parse_row(label, day, times):
    topic, numbers = re.fullmatch(r"([A-Za-z ]+) (\d{3}[a-zA-Z]?(?:, \d{3}[a-zA-Z]?)*)", label).groups()
    weekday, number = re.fullmatch(r"([A-Za-z]+), December (\d{1,2})", day).groups()
    exam = date(2026, 12, int(number))
    if not 9 <= exam.day <= 16 or weekday != WEEKDAY[exam.weekday()]:
        raise ValueError("Review academic year or weekday")
    a, am, b, bm = re.fullmatch(r"(\d{1,2}:\d\d)(?: (AM|PM))? [–-] (\d{1,2}:\d\d) (AM|PM)", times).groups()
    start, end = usc._time(a, (am or bm).lower()), usc._time(b, bm.lower())
    _clock(start, end)
    return [exam.isoformat(), start, end, SUBJECT[topic], numbers.replace(",", "")]


def verify_online():
    import requests
    from bs4 import BeautifulSoup

    rp = RobotFileParser()
    res = requests.get(SITE + "/robots.txt", timeout=15)
    if res.status_code != 404:
        res.raise_for_status()
    rp.parse(res.text.splitlines() if res.ok else [])
    if not all(rp.can_fetch(user, URL) for user in ("*", "GPTBot")):
        raise ValueError("Review site policy")
    res = requests.get(URL, timeout=22, allow_redirects=False)
    if res.status_code != 200:
        raise ValueError("Check public availability")
    page = BeautifulSoup(res.content, "html.parser")
    def plain(tag):
        return " ".join(tag.get_text(" ", strip=True).split())
    if "Fall 2026" not in plain(page):
        raise ValueError("Review term")
    table, = [t for t in page.select("table") if plain(t).startswith("Department and Course Number")
              and "December" in plain(t)]
    rows = [parse_row(*(plain(x) for x in tr.select("td,th"))) for tr in table.select("tr")[1:]]
    if rows != usc_focus._rules()["exam_groups"]:
        raise ValueError("Schedule changed. Review before preparing a new version.")
    return dict(source=URL, groups=len(rows), matched=True)


if __name__ == "__main__":
    print(json.dumps(verify_online()))
