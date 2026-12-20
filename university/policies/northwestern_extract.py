"""Re-extract public Northwestern 5040 subject indexes without retaining people or titles."""
from argparse import ArgumentParser
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import time
from urllib.request import Request, urlopen

from . import _clock, _days


ROOT = "https://class-descriptions.northwestern.edu/5040"
UNITS = ("WCAS", "MEAS", "JOUR", "SESP", "SPCH", "MUSIC")
DAY = {"Mon": "M", "Tues": "T", "Wed": "W", "Thurs": "R", "Fri": "F", "Sa": "S", "Su": "U"}
INTERVAL = re.compile(
    r"((?:Mon|Tues|Wed|Thurs|Fri|Sa|Su)(?:, (?:Mon|Tues|Wed|Thurs|Fri|Sa|Su))*) "
    r"(\d{1,2}:\d\d[AP]M) - (\d{1,2}:\d\d[AP]M)"
)


def _read(path):
    from bs4 import BeautifulSoup

    if not re.fullmatch(r"(?:/(?:[A-Z0-9_]|%26)+){0,3}", path):
        raise ValueError("Unexpected public index path")
    time.sleep(1.5)
    url = ROOT + path
    req = Request(url, headers={"User-Agent": "University timetable research/1.0"})
    with urlopen(req, timeout=25) as response:
        if response.geturl() != url:
            raise ValueError("Changed subject URL")
        raw = response.read()
    return {"source": url, "retrieved": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "response_sha256": sha256(raw).hexdigest()}, BeautifulSoup(raw, "html.parser")


def _text(node):
    return " ".join(node.get_text(" ", strip=True).split())


def _time(clock):
    return datetime.strptime(clock, "%I:%M%p").strftime("%H:%M")


def parse_schedule(tail):
    """Return only strictly parsed time values, or an explicit missing flag."""
    tail = " ".join(tail.split())
    if tail.endswith(" - TBA") or tail in {"TBA", "- TBA"}:
        return [], "tba"
    matches = list(INTERVAL.finditer(tail))
    if not matches or matches[-1].end() != len(tail):
        return [], "unparsed"
    if tail.count(":") != 2 * len(matches):
        return [], "unparsed"
    rows = []
    for m in matches:
        start, end = _time(m[2]), _time(m[3])
        if start >= end:
            return [], "unparsed"
        _clock(start, end)
        rows.append([_days("".join(DAY[x] for x in m[1].split(", "))), start, end])
    return rows, "timed"


def _put(path, data):
    payload = json.dumps(data, ensure_ascii=False)
    if "@" in payload:
        raise ValueError("Unexpected contact field")
    with path.open("x", encoding="utf8") as stream:
        stream.write(payload + "\n")


def parse_subject(page, subject):
    seen = set()
    for anchor in page.select(f'a[href^="{subject}/"]'):
        path = anchor.get("href")
        detail = re.fullmatch(re.escape(subject) + r"/(\d+)", path)
        if not detail:
            raise ValueError("Review class number")
        number = detail[1]
        if number in seen:
            raise ValueError("Duplicate class number")
        seen.add(number)
        course = anchor.find_parent("div", attrs={"aria-labelledby": True}).get("id")
        section = _text(anchor).split(":", 1)[0].strip()
        if not re.fullmatch(r"[A-Z0-9.-]{1,24}", course or ""):
            raise ValueError(f"Unrecognized course identifier for {number}")
        if not re.fullmatch(r"[A-Z0-9.-]{1,12}", section):
            raise ValueError(f"Unrecognized section identifier for {number}")
        times, state = parse_schedule(str(anchor.next_sibling or ""))
        yield [subject, course, number, section, state, times]


def harvest(cache, units=UNITS):
    cache.mkdir(parents=True, exist_ok=True)
    index = cache / "index.json"
    if not index.exists():
        meta, page = _read("")
        if _text(page.h1) != "2026 Fall":
            raise ValueError("Term mismatch")
        meta["listed"] = [a["href"][5:] for a in page.select('a[href^="5040/"]')]
        _put(index, meta)
    listed = json.loads(index.read_text("utf8"))["listed"]
    for unit in units:
        if unit not in UNITS or unit not in listed:
            raise ValueError("Unexpected school")
        path = cache / f"{unit}.json"
        if not path.exists():
            meta, page = _read("/" + unit)
            subjects = [a["href"].split("/")[1] for a in page.select(f'a[href^="{unit}/"]')]
            if not subjects or len(set(subjects)) != len(subjects):
                raise ValueError("Missing or repeated subject")
            _put(path, dict(meta, subjects=subjects))
        subjects = json.loads(path.read_text("utf8"))["subjects"]
        queue = sorted(subjects, key=lambda s: s not in {"ECON", "MATH", "CHEM", "STAT", "COMP_SCI"})
        print(unit, len(subjects), flush=True)
        for subject in queue:
            path = cache / f"{unit}_{subject}.json"
            if path.exists():
                continue
            try:
                src, page = _read("/" + unit + "/" + subject)
                records = list(parse_subject(page, subject))
                if (not page.h1 or _text(page.h1) != "Select a Class"
                        or "2026 Fall" not in _text(page.title)):
                    raise ValueError("Review subject page metadata")
                if not records and page.select("h2[aria-controls]"):
                    raise ValueError("Changed class links")
                _put(path, dict(src, rows=records))
                print(subject, len(records), sum(r[4] == "timed" for r in records), flush=True)
            except (OSError, ValueError, AttributeError) as exc:
                print(unit, subject, type(exc).__name__, getattr(exc, "code", None), flush=True)
                if getattr(exc, "code", None) in (401, 403, 429):
                    raise


CATALOG = "https://catalogs.northwestern.edu/undergraduate/courses-az/"


def _catalog(path):
    from bs4 import BeautifulSoup

    if not re.fullmatch(r"(?:[a-z0-9_%-]+/)?", path):
        raise ValueError("Review subject URL")
    url = CATALOG + path
    time.sleep(1.5)
    req = Request(url, headers={"User-Agent": "University timetable research/1.0"})
    with urlopen(req, timeout=23) as reply:
        if reply.geturl() != url:
            raise ValueError("Check redirected catalog source")
        raw = reply.read()
    page = BeautifulSoup(raw, "html.parser")
    if "2026-2027 Edition" not in _text(page):
        raise ValueError("Changed catalog edition")
    return {"source": url, "retrieved": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "response_sha256": sha256(raw).hexdigest()}, page


def harvest_catalog(cache):
    directory = cache / "catalog"
    directory.mkdir(exist_ok=True, parents=True)
    main = directory / "subjects.json"
    if not main.exists():
        meta, page = _catalog("")
        links = sorted({a["href"].removeprefix("/undergraduate/courses-az/")
                        for a in page.select('a[href^="/undergraduate/courses-az/"]')} - {""})
        _put(main, dict(meta, links=links))
    links = json.loads(main.read_text("utf8"))["links"]
    links = [link for link in links if link != "courses-az.pdf"]
    print(len(links), "catalog subjects", flush=True)
    for path in sorted(links, key=lambda k: k not in {"chem/", "econ/", "bus_inst/"}):
        if not re.fullmatch(r"[a-z0-9_%-]+/", path):
            raise ValueError("Review catalog path")
        dest = directory / (path[:-1] + ".json")
        if dest.exists():
            continue
        try:
            meta, page = _catalog(path)
            courses = []
            titles = page.select(".courseblocktitle")
            for title in titles:
                m = re.match(r"([A-Z0-9_&]+) (\d+[A-Z0-9.-]*)\s", _text(title))
                if m:
                    courses.append(m[1] + " " + m[2])
            _put(dest, dict(meta, title_count=len(titles), codes=courses))
            print(path, len(courses), "/", len(titles), flush=True)
        except (OSError, ValueError) as exc:
            print(path, type(exc).__name__, getattr(exc, "code", None), flush=True)
            if getattr(exc, "code", None) in (401, 403, 429):
                raise


def _json(path):
    return json.loads(path.read_text("utf8"))


def pack(cache, destination):
    """Keep all six division indexes and only directly matching catalog codes."""
    destination.mkdir(exist_ok=True, parents=True)
    subjects = _json(cache / "catalog" / "subjects.json")
    subjects["links"] = [x for x in subjects["links"] if x != "courses-az.pdf"]
    catalog, present = [], set()
    for unit in UNITS:
        header = _json(cache / f"{unit}.json")
        pages = []
        for subject in header["subjects"]:
            page = _json(cache / f"{unit}_{subject}.json")
            pages.append(page)
            for code, course, *_ in page["rows"]:
                present.add(code.replace("%26", "&") + " " + course)
        _put(destination / f"{unit}.json", dict(header, pages=pages))
    for link in subjects["links"]:
        path = cache / "catalog" / (link[:-1] + ".json")
        if not path.exists():
            continue
        src = _json(path)
        codes = src.pop("codes")
        catalog.append(dict(src, parsed_count=len(codes), matches=sorted(set(codes) & present)))
    _put(destination / "catalog.json", dict(subjects, pages=catalog))
    idx = _json(cache / "index.json")
    _put(destination / "index.json", dict(
        idx, school_id="northwestern.edu", term="2026-fall", units=list(UNITS),
        fields=["subject", "course", "class_number", "section", "status", "intervals"],
        interval_fields=["days", "start", "end"]))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--catalog", action="store_true")
    parser.add_argument("--pack", type=Path)
    args = parser.parse_args()
    if args.pack:
        pack(args.cache, args.pack)
    elif args.catalog:
        harvest_catalog(args.cache)
    else:
        harvest(args.cache)
