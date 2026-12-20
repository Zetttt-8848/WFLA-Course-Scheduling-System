"""Refresh public schedule fields only. No class rosters, contacts or names are serialized."""
from collections import Counter
from datetime import date
import argparse
import json
from pathlib import Path
import re

from . import _clock, _days

URL = {
    "pr126": "https://www.cs.princeton.edu/courses/archive/fall26/cos126/schedule/",
    "pr226": "https://www.cs.princeton.edu/courses/archive/fall26/cos226/",
    "nd": "https://academicweb.nd.edu/~m10350/instructors.html",
    "st51": "https://web.stanford.edu/class/math51/moj.html",
    "st": "https://mathematics.stanford.edu/academics/courses"
}
LABEL = {"pr126": "COS 126, Fall 2026", "pr226": "COS 226 Syllabus (Fall 2026)",
         "nd": "Math 10350 Fall 2026", "st51": "Math 51 Autumn 2026"}
WEEK = dict(zip("Monday Tuesday Wednesday Thursday Friday".split(), "MTWRF"))


def plain(node):
    return " ".join(node.get_text(" ", strip=True).split())


def hour(raw):
    if not raw:
        return None
    m = re.fullmatch(r"(\d{1,2})(?::(\d\d))?\s*(am|pm)?", raw.strip().lower())
    if not m or not 1 <= int(m[1]) <= 12:
        raise ValueError("Unknown clock")
    h = int(m[1])
    # Noon and daytime convention only where the department omits an indicator.
    pm = m[3] == "pm" if m[3] else h == 12 or h <= 6
    return f"{h % 12 + 12 * pm:02}:{m[2] or '00'}"


def row(course, section, component, days, start, end, room):
    a, b = hour(start), hour(end)
    if any((a, b, days)):
        _days(days)
        _clock(a, b)
    if not re.fullmatch(r"(?:MATH|COS) [0-9]+[A-Z]*", course):
        raise ValueError("Unexpected course code")
    if section and not re.fullmatch(r"[LP]?[0-9]{2}A?", section):
        raise ValueError("Unexpected section code")
    if room and not re.fullmatch(r"[\w -]*\d[\w -]*|Departmental Room", room):
        raise ValueError("Check room field")
    return dict(course=course, section=section, component=component, days=days or None,
                start=a, end=b, room=room or None,
                clock_basis=None if not days else "published" if all(
                    re.search("[ap]m", t, re.I) for t in (start, end)) else "daytime_interpretation")


def parsed(key, soup):
    if key in LABEL and LABEL[key] not in plain(soup):
        raise ValueError("Term changed")
    tables = soup.select("table")
    if key == "st":
        for tr in soup.select(".hb-table-pattern__body .hb-table-row"):
            def field(name):
                return plain(tr.select_one(".views-field-field-hs-course-" + name))
            if field("academic-year") != "2026 - 2027" or field("section-quarter") != "Autumn":
                continue
            days = "".join(WEEK[d] for d in field("section-days").split())
            yield row(field("code"), None, None, days, field("section-st-time").rstrip("- "),
                      field("section-end-time"), field("section-location"))
    elif key == "st51":
        for i, label, days in ((3, "lecture", "MWF"), (4, "discussion", "TR")):
            rs = tables[i].select("tr")
            if ("Time (MWF)" if i == 3 else "Time (TTh)") not in plain(rs[0]):
                raise ValueError("Check meeting days")
            for r in rs[1:]:
                num, t, room = map(plain, r.select("td")[:3])
                a, b = t.split("-")
                yield row("MATH 51", num, label, days, a, b, room)
    elif key == "nd":
        for i, course, label in ((2, "MATH 10350", "lecture"), (3, "MATH 12350", "tutorial")):
            rs = tables[i].select("tr")
            if (i == 3) != ("TUTORIAL SECTION" in plain(rs[1])):
                raise ValueError("Review tutorial mapping")
            for r in rs[2:]:
                cells = r.select("td")
                num = plain(cells[0])
                if not num:
                    continue
                d, a, sep, b, room = plain(cells[2]).split(" ", 4)
                if sep != "-":
                    raise ValueError("Review Notre Dame format")
                yield row(course, num, label, {"MWF": "MWF", "THURS": "R"}[d], a, b, room)
    else:
        index, course = (0, "COS 126") if key == "pr126" else (1, "COS 226")
        for tr in tables[index].select("tr")[1:]:
            num, time, room = map(plain, tr.select("td")[:3])
            section = re.match(r"(?:Precept |Lecture )?([LP]\d\dA?)\b", num)[1]
            d, a, b = re.fullmatch(r"([^\d]+)([0-9:apm]+)[–-]([0-9:apm]+)", time).groups()
            days = {"Mon/Wed,": "MW", "Tue/Thu,": "TR", "T Th": "TR", "Th": "R", "F": "F"}[d.strip()]
            yield row(course, section, "lecture" if section.startswith("L") else "precept",
                      days, a, b, room)


def refresh(path):
    """Read each public schedule once, recording derived fields only."""
    import requests
    from bs4 import BeautifulSoup
    tables = {}
    for key, url in URL.items():
        r = requests.get(url, timeout=30)
        r.raise_for_status()
        tables[key] = list(parsed(key, BeautifulSoup(r.content, "html.parser")))
    if {k: len(v) for k, v in tables.items()} != dict(st=57, st51=23, pr126=14, pr226=7, nd=26):
        raise ValueError("Schedule size changed. Inspect a new edition separately.")
    data = dict(retrieved=date.today().isoformat(), term="2026-fall", sources=URL, tables=tables)
    with Path(path).open("x", encoding="utf8") as out:
        json.dump(data, out, ensure_ascii=False, indent=2)
        out.write("\n")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("new_file", type=Path)
    refresh(cli.parse_args().new_file)
