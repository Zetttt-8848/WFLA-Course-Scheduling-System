"""Collect only school-published CS section identifiers, clock and cap fields."""
import argparse
from collections import defaultdict
from datetime import date
import json
from pathlib import Path
import re
import time
from urllib.parse import urljoin
from urllib.robotparser import RobotFileParser

BASE = "https://cs.brown.edu/courses/sched/fall/"
ENROLL = "https://cs.brown.edu/courses/enrolling/"
LECTURES = "https://cs.brown.edu/courses/csci0111e/fall26/lectures.html"
LABS = "https://cs.brown.edu/courses/csci0111e/fall26/labs.html"
PATH = re.compile(r"/courses/info/(csci\d+[a-z-]*)/")


def plain(node):
    return " ".join(node.get_text(" ", strip=True).split())


def fields(page):
    if not re.fullmatch(r"CSCI\s?[0-9]{4}[- ]?[A-Za-z]*", plain(page.select_one("h1"))):
        raise ValueError("Unexpected course heading")
    rows = []
    for table in page.select("table"):
        header = table.find_previous("h3")
        if not header or not re.match(r"Fall 2026\b", plain(header)):
            continue
        result = {}
        for tr in table.select("tr"):
            cells = tr.select("td")
            if len(cells) != 2:
                continue
            label = plain(cells[0]).rstrip(":")
            if label not in ("Meets", "Max Seats", "CRN", "Exam Group"):
                continue
            val = plain(cells[1])
            if len(val) > 68 or not re.fullmatch(r"[A-Za-z0-9: ,.()/&–-]*", val):
                raise ValueError("Check clock or ID field")
            if label in result:
                raise ValueError("Duplicate section field")
            result[label] = val
        rows.append(result)
    return rows


def fetch(folder):
    import requests
    from bs4 import BeautifulSoup
    folder.mkdir(exist_ok=True, parents=True)
    client = requests.Session()
    rb = RobotFileParser()
    check = client.get(urljoin(BASE, "/robots.txt"), timeout=20)
    if check.status_code != 404:
        check.raise_for_status()
    rb.parse(check.text.splitlines() if check.ok else [])

    def get(url):
        if not all(rb.can_fetch(agent, url) for agent in ("*", "GPTBot")):
            raise ValueError("Check robots")
        time.sleep(max(1, rb.crawl_delay("*") or 0))
        r = client.get(url, timeout=25)
        r.raise_for_status()
        return BeautifulSoup(r.content, "html.parser")
    today = date.today().isoformat()
    index = get(BASE)
    if "Fall 2026-2027 Schedule" not in plain(index):
        raise ValueError("Check edition")
    slugs = sorted({PATH.fullmatch(a["href"])[1] for a in index.select('a[href*="/courses/info/"]')})
    failures = []
    for key in slugs:
        dest = folder / (key + ".json")
        if dest.exists():
            if json.loads(dest.read_text("utf8"))["retrieved"] != today:
                raise ValueError("Use a new folder")
            continue
        try:
            url = urljoin(BASE, "/courses/info/" + key + "/")
            rows = fields(get(url))
            with dest.open("x", encoding="utf8") as f:
                json.dump(dict(source=url, retrieved=today, rows=rows), f)
        except (requests.RequestException, ValueError) as ex:
            print(key, str(ex)[:90], flush=True)
            failures.append(key)
            if len(failures) > 5:
                break
    if failures:
        raise ValueError(f"Check partial fetch {failures}")
    with (folder / "index.json").open("x", encoding="utf8") as f:
        json.dump(dict(source=BASE, retrieved=today, slugs=slugs), f)


def _date(raw):
    month = {"Sep": 9, "Oct": 10, "Nov": 11, "Dec": 12}
    d, m, n = raw.split()
    v = date(2026, month[m], int(n))
    if "Mon Tue Wed Thu Fri".split()[v.weekday()] != d:
        raise ValueError("Check 0111E weekday")
    return v.isoformat()


def pack(folder, output):
    import requests
    from bs4 import BeautifulSoup

    def page(url):
        time.sleep(1)
        r = requests.get(url, timeout=20)
        r.raise_for_status()
        return BeautifulSoup(r.content, "html.parser")
    index = json.loads((folder / "index.json").read_text("utf8"))
    if index["retrieved"] != date.today().isoformat():
        raise ValueError("Recapture the section pages first")
    grid = page(BASE)
    hours = defaultdict(list)
    if "Fall 2026-2027 Schedule" not in plain(grid):
        raise ValueError("Check grid edition")
    for col in grid.select(".day"):
        weekday = plain(col.select_one(".day-header"))
        if weekday not in "Monday Tuesday Wednesday Thursday Friday".split():
            raise ValueError("Check day label")
        for a in col.select('a[href*="/courses/info/"]'):
            k = PATH.fullmatch(a["href"])[1]
            t = plain(a.select_one(".time")).replace(" ", "")
            if not re.fullmatch(r"[\d:-]+", t):
                raise ValueError("Unknown grid time")
            hours[k].append([weekday, t])
    if sorted(hours) != index["slugs"]:
        raise ValueError("Grid links changed")
    entries = {}
    for slug in index["slugs"]:
        facts = json.loads((folder / (slug + ".json")).read_text("utf8"))
        if len(facts["rows"]) != 1 or facts["retrieved"] != index["retrieved"]:
            raise ValueError("Check revised table")
        entries[slug] = dict(facts, grid=hours[slug])
    meetings = {}
    for name, url in (("lectures", LECTURES), ("labs", LABS)):
        s = page(url)
        if "CSCI 0111E" not in plain(s) or "Fall 2026" not in plain(s):
            raise ValueError("Check lecture or lab edition")
        meetings[name] = {
            "source": url,
            "dates": {int(plain(cells[0])): [_date(t) for t in plain(cells[1]).split(" & ")]
                      for cells in (row.select("td") for row in s.select("tr")[1:])},
        }
    with output.open("x", encoding="utf8") as out:
        json.dump(dict(school_id="brown.edu", term="2026-fall", source=BASE,
                       retrieved=index["retrieved"], sections=entries, cs0111e=meetings),
                  out, indent=2)
        out.write("\n")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("new_folder", type=Path)
    cli.add_argument("--pack", type=Path)
    args = cli.parse_args()
    if args.pack:
        pack(args.new_folder, args.pack)
    else:
        fetch(args.new_folder)
