"""Pull the two Tufts CS public HTML tables. Drop narrative fields and personnel."""
import argparse
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import re

SCHEDULE = "https://www.cs.tufts.edu/schedules/fall2026"
UG = "https://www.cs.tufts.edu/t/courses/description/undergraduate"
CS118 = "https://www.cs.tufts.edu/comp/118/schedule.html"
ID = re.compile(r"((?:CS|EN|DS) \d+)-(\d\d|M1)")
LOCATION = re.compile(r"[A-Za-z0-9() ]+\d+|Online|TBA")
PART = re.compile(r"([MTWRF]+) (\d\d?:\d\dp?)-(\d\d?:\d\dp?) (.*?)(?= [MTWRF]+ \d\d?:|$)")


def plain(x):
    return " ".join(x.get_text(" ", strip=True).split())


def extract(schedule, courses):
    if "COURSE SCHEDULE: fall 2026" not in plain(schedule):
        raise ValueError("Check schedule term")
    if "Computer Science Undergraduate Course Descriptions" not in plain(courses):
        raise ValueError("Check UG scope")
    catalog = set()
    for h in courses.select("h1.withhr"):
        m = re.match(r"((?:CS|EN|DS) \d+)-", plain(h))
        if m:
            catalog.add(m[1])
    rows = {}
    for line in schedule.select("tr"):
        cells = line.select("td")
        if len(cells) != 3:
            raise ValueError("Check columns")
        key, raw = plain(cells[0]), plain(cells[2])
        matched = ID.fullmatch(key)
        if not matched or key in rows:
            raise ValueError("Missing or duplicate section")
        times = PART.findall(raw)
        if not all(LOCATION.fullmatch(t[-1]) for t in times) or (
                raw != " ".join(f"{d} {a}-{b} {room}" for d, a, b, room in times) and raw != "F"):
            raise ValueError(f"Check room and time field for {key}")
        req = [plain(p) for p in cells[1].select("p.courseinfo")
               if plain(p).startswith("Enrollment Reqs:")]
        if len(req) > 1:
            raise ValueError("Check multiple sets of requirements")
        # A change to a public requirement invalidates the manually coded rule.
        rows[key] = dict(course=matched[1], section=matched[2],
                         code_in_ug_history=matched[1] in catalog,
                         raw_time=raw, requirements_sha256=(
                             sha256(req[0].encode("utf8")).hexdigest() if req else None))
    if len(rows) != 80:
        raise ValueError("Check schedule revision")
    return rows


def dated_schedule(page):
    if "CS 118" not in plain(page) or "Fall 2026" not in plain(page):
        raise ValueError("Check CS 118 term")
    dates, cancellations, switched = {}, [], []
    for item in page.select("h3"):
        h = plain(item)
        m = re.match(r"^(M|W|Tu), (\d\d)/(\d\d)(?:, L (\d+):|: No class)", h)
        if not m:
            continue
        day = date(2026, int(m[2]), int(m[3]))
        if day.weekday() != {"M": 0, "Tu": 1, "W": 2}[m[1]]:
            raise ValueError("Unexpected CS 118 weekday")
        if m[4]:
            dates[int(m[4])] = day.isoformat()
            if "Wednesday schedule day" in h:
                switched.append(day.isoformat())
        else:
            cancellations.append(day.isoformat())
    if list(dates) != list(range(1, 27)) or len(cancellations) != 3 or len(switched) != 1:
        raise ValueError("Check lecture schedule changes")
    return dict(source=CS118, numbered_lectures=list(dates.values()),
                no_class=cancellations, wednesday_schedule=switched)


def refresh(path):
    from bs4 import BeautifulSoup
    import requests

    def page(url):
        r = requests.get(url, timeout=25)
        r.raise_for_status()
        return BeautifulSoup(r.content, "html.parser")
    rows = extract(page(SCHEDULE), page(UG))
    data = dict(school_id="tufts.edu", term="2026-fall", retrieved=date.today().isoformat(),
                source=SCHEDULE, undergraduate_source=UG, sections=rows,
                cs118_dates=dated_schedule(page(CS118)))
    with path.open("x", encoding="utf8") as h:
        json.dump(data, h, indent=2)
        h.write("\n")


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("new_path", type=Path)
    refresh(args.parse_args().new_path)
