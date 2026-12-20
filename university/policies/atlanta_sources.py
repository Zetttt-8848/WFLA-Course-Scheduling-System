"""Official Atlanta AV room listings and Georgia Tech's public Fall 2026 Math schedule."""
from __future__ import annotations

from argparse import ArgumentParser
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import time
from urllib.request import Request, urlopen


AV = "https://avservices.gatech.edu"
BUILDINGS = AV + "/buildings/GA/Atlanta/"
SCHEDULE = "https://math.gatech.edu/undergraduate/class-schedule-fall-2026"
CATALOG = "https://catalog.gatech.edu/courses-undergrad/math/"
LINKS = "https://math.gatech.edu/node/99"
HISTORY = {
    "2025": "https://registrar.gatech.edu/public/files/Centrally%20Scheduled%20Room%20List%202025_0.pdf",
    "spring27": "https://registrar.gatech.edu/public/files/Spring%2027%20Centrally%20Scheduled%20Room%20List.pdf",
}


def _text(tag):
    return " ".join(tag.get_text(" ", strip=True).split())


def _read(url):
    from bs4 import BeautifulSoup
    if url not in {BUILDINGS, SCHEDULE, CATALOG, LINKS} and not re.fullmatch(
            re.escape(AV) + r"/building/[A-Za-z0-9]+/", url):
        raise ValueError("Unexpected institutional URL")
    for attempt in range(3):
        # The AV host requests a five-second crawl delay. No booking pages or APIs.
        time.sleep((5.3 if url.startswith(AV) else 1.2) + attempt * 4)
        req = Request(url, headers={"User-Agent": "University timetable research/1.0"})
        try:
            with urlopen(req, timeout=25) as response:
                raw = response.read()
            page = BeautifulSoup(raw, "html.parser")
        except OSError as exc:
            if attempt == 2 or getattr(exc, "code", None) in (401, 403, 429):
                raise
            continue
        meta = {"url": url, "retrieved": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "sha256": sha256(raw).hexdigest()}
        return meta, page


def _put(path, src, facts):
    data = json.dumps({"source": src, "facts": facts}, ensure_ascii=False)
    if "@" in data:
        raise ValueError("Unexpected possible contact data")
    path.write_text(data, "utf8")


def inventory(cache):
    cache.mkdir(exist_ok=True, parents=True)
    idx = cache / "buildings.json"
    if not idx.exists():
        meta, page = _read(BUILDINGS)
        buildings = {}
        for card in page.select(".building-card"):
            href = card.select_one('a[href*="/building/"]')["href"]
            m = re.fullmatch(r"/building/([A-Za-z0-9]+)/", href)
            if not m or m[1] in buildings:
                raise ValueError("Unexpected building card")
            buildings[m[1]] = _text(card.select_one(".card-title"))
        if not buildings:
            raise ValueError("Empty inventory index")
        _put(idx, meta, buildings)
    codes = json.loads(idx.read_text("utf8"))["facts"]
    for n, code in enumerate(codes, 1):
        if not re.fullmatch(r"[A-Za-z0-9]+", code):
            raise ValueError("Invalid building code")
        path = cache / (code + ".json")
        if path.exists():
            continue
        meta, page = _read(AV + "/building/" + code + "/")
        cards = page.select(".room-card")
        rooms = []
        for item in cards:
            room = _text(item.select_one(".card-title"))
            seating = re.search(r"\bSeating:\s*(\d+)\b", _text(item))
            rooms.append([room, int(seating[1]) if seating else None])
        if "Audiovisual Services" not in _text(page.title):
            raise ValueError("Unexpected AV inventory page")
        _put(path, meta, rooms)
        print(n, len(codes), code, len(rooms), flush=True)


def _math_rows(page):
    rows = page.select("tr")
    header = [_text(x) for x in rows[0].select("th,td")]
    if header != ["CRN", "COURSE", "Section", "Instructor (s)", "Days", "Time (start)",
                  "Time (end)", "Building", "Room"]:
        raise ValueError("Review the public schedule columns")
    return [[_text(x) for i, x in enumerate(row.select("th,td")) if i != 3] for row in rows[1:]]


def _catalog(page):
    if "2026-2027" not in _text(page):
        raise ValueError("Review catalog edition")
    courses = []
    for title in page.select(".courseblocktitle"):
        m = re.fullmatch(r"MATH ([A-Z0-9]+)\. .+\. ([0-9,-]+) Credit Hours?\.", _text(title))
        if not m:
            raise ValueError("Unexpected catalog entry")
        courses.append([m[1], m[2]])
    return courses


def _linked(page):
    policy = _text(page)
    m = re.search(r"MATH ((?:\d{4}, )+\d{4}, and \d{4}) require both lecture and studio components",
                  policy)
    if not m or "matching lecture and studio sections use the same letter" not in policy.lower():
        raise ValueError("Verify current linking rules")
    return re.findall(r"\d{4}", m[1])


def academics(cache):
    cache.mkdir(exist_ok=True, parents=True)
    for name, url, extract in (("math", SCHEDULE, _math_rows), ("ug", CATALOG, _catalog),
                               ("policy", LINKS, _linked)):
        path = cache / (name + ".json")
        if not path.exists():
            src, page = _read(url)
            _put(path, src, extract(page))


def _history(data):
    import pymupdf
    pattern = re.compile(r"(?<!\w)(\d{3}[A-Za-z]?) ([0-9a-zA-Z-]+) (\d+) "
                         r"((?:DLPE - )?(?:Frugal|Integrated|Limited))\b(.*)")
    with pymupdf.open(stream=data, filetype="pdf") as pdf:
        for n, page in enumerate(pdf, 1):
            for line in page.get_text("text", sort=True).splitlines():
                line = " ".join(line.split())
                m = pattern.search(line)
                if not m:
                    if re.search(r"\b(?:Integrated|Frugal|Limited)\b|\b\d{3}\w? \S+ \d+\b", line):
                        raise ValueError(f"Review registrar room columns: {line!r}")
                    continue
                flags = [key for key, word in (
                    ("active_learning", "active learning"), ("distance_learning", "distance learning"),
                    ("accessibility_warning", "not ada"), ("restricted", "restricted"),
                    ("computer_lab", "computer lab"), ("offline_note", "offline"),
                    ("tbd", "tbd")) if word in m[5].lower()]
                yield [m[1].lower(), m[2], int(m[3]), m[4], flags, n]


def history(cache):
    cache.mkdir(exist_ok=True, parents=True)
    for key, url in HISTORY.items():
        path = cache / ("history-" + key + ".json")
        if path.exists():
            continue
        time.sleep(1.2)
        with urlopen(Request(url, headers={"User-Agent": "University timetable research/1.0"}),
                     timeout=30) as response:
            data = response.read()
        meta = {"url": url, "retrieved": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "sha256": sha256(data).hexdigest()}
        _put(path, meta, list(_history(data)))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    folder = parser.parse_args().cache
    academics(folder)
    history(folder)
    inventory(folder)
