"""Extract time, course and location facts from five scoped Fall 2026 public pages."""
import argparse
from datetime import date
import json
from pathlib import Path
import re

URL = {
    "ufl.edu": "https://hamilton.ufl.edu/courses/fall-2026-courses/",
    "uci.edu": "https://sites.its.uci.edu/~mmcnally/its-tp26.html",
    "georgetown.edu": "https://sociology.georgetown.edu/course/",
    "wustl.edu": "https://anthropology.washu.edu/undergraduate-course-offerings",
    "vanderbilt.edu": "https://admissions.vanderbilt.edu/visit/class-visits/"
}
UF, UCI, GU, WU, VU = URL
SIZES = {UF: 74, UCI: 21, GU: 18, WU: 28, VU: 272}
UF_CATALOG = "https://catalog.ufl.edu/UGRD/courses/hamilton/"
VU_UNITS = ["arts_and_science", "engineering", "peabody", "connected_computing"]


def plain(x):
    return " ".join(x.get_text(" ", strip=True).split())


def _base(n, course, raw_time, **fields):
    if course and not re.fullmatch(r"[A-Z& ]+\d{1,4}(?:/\d+/\d+|/\d+|[A-Z])?", course):
        raise ValueError("Check course code")
    if not re.fullmatch(r"[MWFTtHRhA-Za-z0-9 ,.:–-]*", raw_time):
        raise ValueError("Check clock characters")
    return dict(ordinal=n, course=course, raw_time=raw_time or None, **fields)


def florida(s):
    if not any(plain(h) == "Fall 2026" for h in s.select("h1,h2,h3")):
        raise ValueError("Check term")
    for n, line in enumerate(s.select("table tr")[1:], 1):
        cells = line.select("td,th")
        if not cells:
            continue
        course, _, number, _, room, weekday, time = map(plain, cells)
        if not re.fullmatch(r"\d{5}", number) or (room and not re.fullmatch(r"CSE \d{4}", room)):
            raise ValueError("Check UF class code or room")
        a = cells[1].select_one("a[href]")
        link = a["href"] if a else None
        if link and not re.fullmatch(r"https://hamilton.ufl.edu/course/[a-z0-9-]+/", link):
            raise ValueError("Unexpected UF course URL")
        yield _base(n, course, time, number=number, room=room or None, weekday=weekday or None,
                    detail=link)


def irvine(s):
    table = s.select("table")[1]
    if plain(table.select_one("tr")) != "FALL 2026":
        raise ValueError("Check term")
    for n, line in enumerate(table.select("tr")[2:], 1):
        cells = line.select("td,th")
        if len(cells) == 1 and "Back to top" in plain(cells[0]):
            continue
        course, title, _, clock = map(plain, cells)
        yield _base(n, course.upper(), clock, online_label="[online]" in title.lower())


def georgetown(s):
    table = s.select_one("table")
    if plain(table.find_previous("h2")) != "Fall 2026 Courses":
        raise ValueError("Check term")
    for n, line in enumerate(table.select("tr")[1:], 1):
        code, _, _, time = map(plain, line.select("th,td"))
        m = re.fullmatch(r"(\d{4})(?:-(\d{2}))?", code)
        yield _base(n, "SOCI " + m[1], time, section=m[2])


def washu(s):
    table = s.select_one("table")
    if "Fall 2026" not in table.find_previous(string=re.compile(r"(?:Fall|Spring) 202\d")):
        raise ValueError("Check term")
    for n, line in enumerate(table.select("tr")[1:], 1):
        code, _, credits, days, time, _, tag = map(plain, line.select("th,td"))
        if tag not in {"", "GH", "E"}:
            raise ValueError("Check GH/E")
        yield _base(n, code, days + " " + time, credits=int(credits), gh_e=tag or None)


def vanderbilt(s):
    if not all(t in plain(s) for t in ("Fall 2026 Break and Exam Schedule",
                                        "ENGINEERING COURSES FOR VISITATION - FALL 2026")):
        raise ValueError("Review visitation edition")
    for i, table in enumerate(s.select("table")):
        remaining = 0
        for n, line in enumerate(table.select("tr")[1:], 1):
            cells = line.select("th,td")
            fields = list(map(plain, cells))
            if i == 1:
                if len(cells) == 6 and not remaining:
                    raw_code = fields[0]
                    remaining = int(cells[0].get("rowspan", "1"))
                elif not remaining or len(cells) != 4:
                    raise ValueError("Check engineering rowspans")
                remaining -= 1
                d, t, room = fields[-3:]
                time = f"{d} {t}"
            else:
                raw_code = fields[1]
                room = fields[3] if i != 2 else None
                d, a, b = fields[-3:]
                time = f"{d} {a}-{b}"
            if room and not re.fullmatch(r"[\w .,'’/()-]+\d\w*", room):
                raise ValueError("Check room format")
            if raw_code.isdecimal():
                code, section = None, None
            else:
                m = re.fullmatch(r"([A-Z& ]+ \d{4}(?:W|/2/3)?)(?:[. ](\d{2}))?", raw_code)
                if not m:
                    raise ValueError("Check Vanderbilt numbering")
                code, section = m.groups()
            yield _base(n, code, time, unit=VU_UNITS[i], raw_course=raw_code, section=section,
                        room=room)
        if remaining:
            raise ValueError("Incomplete rowspans")


def refresh(path):
    import requests
    from bs4 import BeautifulSoup

    def page(url):
        r = requests.get(url, timeout=25)
        r.raise_for_status()
        return BeautifulSoup(r.content, "html.parser")
    out = dict(retrieved=date.today().isoformat(), term="2026-fall", sources=URL, schools={},
               uf_undergraduate_source=UF_CATALOG)
    for key, parser in zip(URL, [florida, irvine, georgetown, washu, vanderbilt]):
        data = list(parser(page(URL[key])))
        if len(data) != SIZES[key]:
            raise ValueError("Check page changes for " + key)
        out["schools"][key] = data
    catalog = page(UF_CATALOG)
    if "2026-2027" not in plain(catalog):
        raise ValueError("Check Hamilton edition")
    labels = set()
    for node in catalog.select(".courseblock"):
        m = re.match(r"([A-Z]{3} \d{4})\b", plain(node))
        if m:
            labels.add(m[1])
    for row in out["schools"][UF]:
        row["ug_catalog"] = row["course"] in labels
    with path.open("x", encoding="utf8") as h:
        json.dump(out, h, ensure_ascii=False, indent=2)
        h.write("\n")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("new_file", type=Path)
    refresh(cli.parse_args().new_file)
