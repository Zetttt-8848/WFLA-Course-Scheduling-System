"""Two term-specific departmental schedules, without titles or staff fields."""
from argparse import ArgumentParser
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
from urllib.request import Request, urlopen

from . import _clock, _days


URL = {
    "philos": "https://philosophy.ucla.edu/wp-content/uploads/2026/10/26FALL-SOC.pdf",
    "philos_index": "https://philosophy.ucla.edu/courses-schedule/courses-and-schedules/",
    "chem": "https://www.chemistry.ucla.edu/wp-content/uploads/2026/06/Fall-2026-Enrollment-Rules.pdf",
    "cs31": "https://web.cs.ucla.edu/classes/fall26/cs31/syllabus.html",
    "engineering": "https://engineering.dartmouth.edu/courses/schedules",
    "undergraduate": "https://engineering.dartmouth.edu/courses/undergraduate",
}


def _source(name):
    url = URL[name]
    req = Request(url, headers={"User-Agent": "University timetable research/1.0"})
    with urlopen(req, timeout=22) as response:
        if response.geturl() != url:
            raise ValueError("Source redirect")
        raw = response.read()
    return {"url": url, "retrieved": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "response_sha256": sha256(raw).hexdigest()}, raw


def _text(tag):
    return " ".join(tag.get_text(" ", strip=True).split())


def _ucla_time(clock):
    return datetime.strptime(clock + "M", "%I:%M%p").strftime("%H:%M")


def philosophy(raw):
    import pymupdf

    with pymupdf.open(stream=raw, filetype="pdf") as doc:
        for page in doc:
            words = page.get_text("words")
            # Exclude title and instructor columns. Section labels can be
            # just over one point lower than their row on page three.
            for item in words:
                if round(item[0]) != 53 or item[4] == "Catalog":
                    continue
                row = [x[4] for x in words if abs(x[1] - item[1]) < 2.1
                       and (round(x[0]) == 53 or 300 <= x[0] < 602)]
                number, component, section, days, time, *place = row
                if (not re.fullmatch(r"[CM]?\d+[A-Z]?", number)
                        or component not in {"LEC", "DIS", "SEM"}
                        or not re.fullmatch(r"\d{3}[A-Z]?", section)
                        or len(place) not in (2, 3)
                        or not all(re.fullmatch("[A-Z0-9]+", w) for w in place)):
                    raise ValueError("Review PDF column positions")
                start, end = map(_ucla_time, time.split("-"))
                _clock(start, end)
                yield {"course": "PHILOS " + number, "component": component,
                       "section": section, "days": _days(days), "start": start,
                       "end": end, "building": " ".join(place[:-1]), "room": place[-1],
                       "source_key": "philos", "page": page.number + 1}


def _cs31_time(t):
    h, _, minutes = t.partition(":")
    hour = int(h)
    if hour not in range(1, 13):
        raise ValueError("Unexpected CS 31 time")
    return f"{hour + (12 if hour < 8 else 0):02d}:{minutes or '00'}"


def cs31(raw):
    from bs4 import BeautifulSoup

    page = BeautifulSoup(raw, "html.parser")
    if "CS 31 Fall 2026" not in _text(page.title):
        raise ValueError("Term mismatch")
    for cell in page.select("table")[1].select("td"):
        if not _text(cell):
            continue
        # Stop before all instructor or TA fields.
        label, time, room = list(cell.stripped_strings)[:3]
        kind, section = label.split()
        if kind not in ("Lecture", "Discussion") or not re.fullmatch("[12][A-Z]?", section):
            raise ValueError("Review CS 31 section")
        days, clocks = time.split()
        start, end = map(_cs31_time, clocks.split("-"))
        _clock(start, end)
        if room == "180 Engr VI (Mong)":
            building, space = "ENGR VI", "180"
        else:
            building, space = room.upper().rsplit(" ", 1)
        if not re.fullmatch(r"[A-Z ]+", building) or not re.fullmatch(r"[A-Z]?\d+", space):
            raise ValueError("Unexpected classroom")
        yield {"course": "COM SCI 31", "component": kind.upper()[:3], "section": section,
               "days": _days(days), "start": start, "end": end,
               "building": building, "room": space, "source_key": "cs31", "clock": time}


def ucla():
    from bs4 import BeautifulSoup

    sources, rows = {}, []
    for key in ("philos_index", "philos", "cs31", "chem"):
        sources[key], raw = _source(key)
        if key == "philos_index":
            page = BeautifulSoup(raw, "html.parser")
            if not any(_text(a) == "Fall 2026" and a["href"].replace("http:", "https:") == URL["philos"]
                       for a in page.select("a[href]")):
                raise ValueError("Review term index")
        elif key == "philos":
            rows.extend(philosophy(raw))
        elif key == "cs31":
            rows.extend(cs31(raw))
    return {"sources": sources, "rows": rows}


def _listed_courses(page):
    if not any(_text(tag) == "All Undergraduate Courses" for tag in page.select("h2")):
        raise ValueError("Expected undergraduate course list")
    result = {}
    for item in page.select("li.accordion-item"):
        anchor = item.select_one("a[href^='#eng']")
        if not anchor:
            continue
        code = anchor["href"][1:]
        if not re.fullmatch(r"eng[gs]\d+(?:-\d+)?", code):
            raise ValueError("Review course code")
        info = item.find(id=code)
        rec = {"prereq_heading": False, "cross_listing_heading": False}
        for h in info.select("h4"):
            kind = _text(h)
            if kind == "Cross Listed Courses":
                rec["cross_listing_heading"] = True
            if kind != "Prerequisites":
                continue
            rec["prereq_heading"] = True
            clause = _text(h.find_next_sibling())
            # Keep only simple AND lists. No conversion of alternate credit,
            # placement, concurrent study or unspecified permission to a gate.
            token = r"[A-Z]{2,6} \d+(?:\.\d+)?"
            if re.fullmatch(token + r"(?:, " + token + r")*(?:,? and " + token + r")?\.?", clause):
                rec["required_all"] = re.findall(token, clause)
        if code in result:
            raise ValueError("Repeated undergraduate course link")
        result[code] = rec
    if not result:
        raise ValueError("No undergraduate courses found")
    return result


def dartmouth():
    from bs4 import BeautifulSoup

    sources = {}
    sources["undergraduate"], raw = _source("undergraduate")
    listed = _listed_courses(BeautifulSoup(raw, "html.parser"))
    sources["engineering"], raw = _source("engineering")
    page = BeautifulSoup(raw, "html.parser")
    table, = [t for t in page.select("table")
              if _text(t.find_previous(["h2", "h3", "h4"])) == "Fall 2026"]
    trs = table.select("tr")
    if [_text(x) for x in trs[0].find_all(["th", "td"])] != [
            "Course", "Title", "Time", "Location", "Instructor(s)"]:
        raise ValueError("Review engineering schedule header")
    rows = []
    for line, tr in enumerate(trs[1:], 1):
        cells = tr.select("td")
        name, clock, room = map(_text, (cells[0], cells[2], cells[3]))
        anchor = cells[0].select_one("a")
        code = anchor["href"].removeprefix("/courses/") if anchor else None
        if (not re.fullmatch(r"[A-Z]{2,6} \d+(?:\.\d+)?", name)
                or not re.fullmatch(r"[A-Za-z0-9:,/ -]+", clock)
                or not re.fullmatch(r"[A-Za-z0-9() ]*", room)
                or (code and not re.fullmatch(r"[a-z0-9-]+", code))):
            raise ValueError(f"Review engineering line {line}")
        rows.append({"line": line, "course": name, "course_link": code,
                     "raw_time": clock, "room": room or None, "source_key": "engineering",
                     "undergraduate": listed.get(code) if code else None})
    return {"sources": sources, "catalog_links": len(listed), "rows": rows}


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("school", choices=("ucla.edu", "dartmouth.edu"))
    parser.add_argument("--dest", type=Path, required=True)
    args = parser.parse_args()
    data = (ucla if args.school == "ucla.edu" else dartmouth)()
    data.update(school_id=args.school, term="2026-fall")
    args.dest.mkdir(exist_ok=True, parents=True)
    with (args.dest / (args.school + ".json")).open("x", encoding="utf8") as stream:
        json.dump(data, stream, indent=1, ensure_ascii=False)
        stream.write("\n")
    print(args.school, len(data["rows"]))


if __name__ == "__main__":
    main()
