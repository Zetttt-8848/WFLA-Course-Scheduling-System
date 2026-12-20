"""Read two public EECS timetables. No requests to the enrollment system."""
from argparse import ArgumentParser
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
from urllib.request import Request, urlopen

from . import _clock, _days


SCHEDULE = {
    key: f"https://www2.eecs.berkeley.edu/Scheduling/{key}/schedule-f.html"
    for key in ("CS", "EE")
}
WEEK = dict(zip(("Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"), "MTWRFSU"))
HEADERS = ["CCN", "Course", "Sec", "Type", "Title", "Instructor", "Day/Time", "Location"]


def _text(tag):
    return " ".join(tag.get_text(" ", strip=True).split())


def _lines(cell):
    """Preserve internal empty room lines before zipping meeting details."""
    lines = [""]
    for node in cell.children:
        if node.name == "br":
            lines.append("")
        else:
            lines[-1] += str(node) if node.name is None else _text(node)
    values = [" ".join(v.split()) for v in lines]
    if not values[-1]:
        values.pop()
    return values


def parse_slot(value):
    parts = re.fullmatch(r"((?:Mo|Tu|We|Th|Fr|Sa|Su)+) (\d\d:\d\d)-(\d\d:\d\d)", value)
    if not parts:
        raise ValueError("Unexpected section time")
    _clock(parts[2], parts[3])
    days = _days("".join(WEEK[k] for k in re.findall("..", parts[1])))
    return days, parts[2], parts[3]


def parse(key, raw):
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(raw, "html.parser")
    if not _text(soup.title).startswith(key + " Fall 2026 Class Schedule"):
        raise ValueError("Changed term or timetable")
    trs = soup.select("tr")
    if [_text(x) for x in trs[0].find_all("th")] != HEADERS:
        raise ValueError("Schedule fields changed")
    for tr in trs[1:]:
        cells = tr.find_all(["th", "td"])
        if len(cells) != len(HEADERS):
            raise ValueError("Missing schedule field")
        ccn, course, section, component = map(_text, cells[:4])
        if (not re.fullmatch(r"\d{5}", ccn)
                or not re.fullmatch(r"(?:COMPSCI|EECS|ELENG) [A-Z0-9]+", course)
                or not re.fullmatch(r"[A-Z0-9]+", section)
                or not re.fullmatch(r"[A-Z]{3}", component)):
            raise ValueError("Unexpected section identifiers")
        times, rooms = _lines(cells[6]), _lines(cells[7])
        if len(rooms) != len(times):
            raise ValueError("Unaligned room and time rows")
        meetings = []
        for slot, place in zip(times, rooms):
            if not slot:
                if place:
                    raise ValueError("Unexpected room without meeting time")
                continue
            days, start, end = parse_slot(slot)
            if place and not re.fullmatch(r"[A-Za-z0-9 /.'&-]{1,90}", place):
                raise ValueError("Unexpected room field")
            meetings.append({"days": days, "start": start, "end": end, "room": place or None})
        yield {"ccn": ccn, "course": course, "section": section,
               "component": component, "meetings": meetings}


def extract(key):
    url = SCHEDULE[key]
    req = Request(url, headers={"User-Agent": "University timetable research/1.0"})
    with urlopen(req, timeout=25) as response:
        if response.geturl() != url:
            raise ValueError("Review redirected schedule before extraction")
        raw = response.read()
        version = datetime.now(timezone.utc).isoformat(timespec="seconds")
    records = list(parse(key, raw))
    if not records or len(records) != len({r["ccn"] for r in records}):
        raise ValueError("Missing or repeated CCN")
    return {
        "school_id": "berkeley.edu", "term": "2026-fall", "source": url,
        "retrieved": version, "response_sha256": sha256(raw).hexdigest(),
        "fields": ["CCN", "Course", "Sec", "Type", "Day/Time", "Location"],
        "records": records,
    }


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--dest", type=Path, required=True)
    args = parser.parse_args()
    args.dest.mkdir(parents=True, exist_ok=True)
    for key in SCHEDULE:
        data = extract(key)
        with (args.dest / (key + ".json")).open("x", encoding="utf8") as stream:
            json.dump(data, stream, ensure_ascii=False, indent=1)
            stream.write("\n")
        print(key, len(data["records"]))


if __name__ == "__main__":
    main()
