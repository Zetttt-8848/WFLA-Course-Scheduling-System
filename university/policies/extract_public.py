"""Rebuild nonpersonal meeting evidence from public schedule documents.

No traffic by default. The CLI works on previously downloaded public files.
The documented public API mode, if enabled, drops names and prose in memory.
"""
from __future__ import annotations

from argparse import ArgumentParser
from collections import Counter, defaultdict
from datetime import date, datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import time
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET

from .offerings import SCHEMA, TERM

IL = "https://courses.illinois.edu/cisapp/explorer/schedule/2026/fall"
CAL = "https://schedules.caltech.edu/FA2026-27.pdf"
API_GUIDE = "https://answers.illinois.edu/88215"
CAL_GUIDE = "https://schedules.caltech.edu/abbreviations.html"
IL_ROOMS = "https://www.registrar.illinois.edu/faculty-staff/course-catalog-and-scheduling/classroom-capacities/"
CAL_ROOMS = "https://www.directory.caltech.edu/Auditoriums"
LIMIT = 780 * 1024


def pack(dest, school, version, sources, datasets, **notes):
    """Write deterministic UTF-8 shards. No unexpected columns can be serialized."""
    root = Path(dest) / school
    root.mkdir(exist_ok=True, parents=True)
    meta = {"school_id": school, "term": TERM, "version": version, "sources": sources,
            "schema": {key: SCHEMA[key] for key in datasets}, "parts": {}, **notes}
    for kind, records in datasets.items():
        chunks = meta["parts"][kind] = []
        blob = bytearray()

        def flush():
            if not blob:
                return
            name = f"{kind}-{len(chunks)+1:03d}.jsonl"
            (root / name).write_bytes(blob)
            chunks.append({"name": name, "records": blob.count(b"\n"), "sha256": sha256(blob).hexdigest()})
            blob.clear()

        for item in records:
            if set(item) - set(SCHEMA[kind]):
                raise ValueError(f"Unexpected {kind} columns")
            if item["source_key"] not in sources:
                raise ValueError("Unknown source")
            values = [item.get(key) for key in SCHEMA[kind]]
            line = (json.dumps(values, ensure_ascii=False, separators=(",", ":")) + "\n").encode()
            # A literal trailing @ can occur in a public section code.
            if len(line) >= LIMIT or re.search(rb"[A-Za-z0-9._-]@[A-Za-z0-9._-]", line):
                raise ValueError("Review oversize or unexpected data before exporting")
            if len(blob) + len(line) > LIMIT:
                flush()
            blob.extend(line)
        flush()
    (root / "index.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n",
                                    encoding="utf8", newline="\n")
    return meta


def _value(node, name):
    text = (node.findtext(name) or "").strip()
    return text or None


def _clock(value):
    if not value or value in {"ARRANGED", "TBA"}:
        return None
    return datetime.strptime(value, "%I:%M%p").strftime("%H:%M")


def _dates(section, meeting):
    if text := _value(meeting, "meetingDateRange"):
        if not re.fullmatch(r"\d\d/\d\d/\d\d(?:-\d\d/\d\d/\d\d)?", text):
            return None, None, "unrecognized_meeting_range"
        dates = [datetime.strptime(tok, "%m/%d/%y").date().isoformat() for tok in text.split("-")]
        return dates[0], dates[-1], "meeting"
    bounds = [_value(section, field) for field in ("startDate", "endDate")]
    if not all(bounds):
        return None, None, None
    first, last = [datetime.strptime(x, "%m-%d-%yZ").date().isoformat() for x in bounds]
    return first, last, "section"


def _codes(section):
    text = " ".join(t.text or "" for t in section if t.tag in {
        "sectionNotes", "sectionCoRequest", "sectionText", "sectionCappArea", "sectionRegistrationNotes"})
    links = [{"course": code, "ref": ref} for code, ref in re.findall(
        r"(?i:must enroll concurrently in) ([A-Z]{2,8} \d{3}[A-Z]?) (\d{5})\b", text)]
    checks = {
        "ug_restricted": "restricted to undergraduate - urbana-champaign",
        "graduate_restricted": "restricted to graduate - urbana-champaign",
        "not_for_ug": "not intended for undergraduate - urbana-champaign",
        "not_for_graduate": "not intended for graduate - urbana-champaign",
    }
    flags = [k for k, pattern in checks.items() if pattern in text.lower()]
    for key in ("sectionNotes", "sectionCoRequest", "sectionText", "sectionCappArea",
                "sectionRegistrationNotes", "specialApproval"):
        if section.find(key) is not None:
            flags.append(key)
    return links, flags


def _course(c, subject, source):
    text = _value(c, "courseSectionInformation") or ""
    same = re.findall(r"\bsame as ([A-Z]{2,8} \d{3}[A-Z]?(?:(?:, | and |, and )[A-Z]{2,8} \d{3}[A-Z]?)*)",
                      text, re.I)
    cross = sorted({name for item in same for name in re.findall(r"[A-Z]{2,8} \d{3}[A-Z]?", item)})
    record = {"subject": subject, "course": c.get("id"), "cross_list": cross,
              "nominal_credits": _value(c, "creditHours"), "source_key": source}
    flags = [k for k in ("sectionCappArea", "sectionRegistrationNotes", "classScheduleInformation")
             if c.find(k) is not None]
    for level in ("undergraduate", "graduate"):
        pattern = r"\b(\d+(?:\.\d+)?(?:\s+(?:or|to|and)\s+\d+(?:\.\d+)?)?)\s+" + level + r"\s+hours?\b"
        values = sorted({v.lower() for v in re.findall(pattern, text, re.I)})
        record[level + "_hours"] = values or None
        if "no " + level + " credit" in text.lower():
            flags.append("no_" + level + "_credit")
    record["course_flags"] = flags
    note = (_value(c, "classScheduleInformation") or "").lower()
    components = []
    for phrase in re.findall(r"must (?:also )?(?:register|enroll) (?:for|in) [^.;]{1,120}", note):
        if " and " in phrase:
            codes = re.findall(r"\b(?:lecture|lab(?:oratory)?(?:-discussion)?|discussion|quiz|recitation)\b",
                               phrase)
            if len(codes) == 2:
                components.append(codes)
    record["components"] = components
    return record


def illinois_rows(root):
    """Use the labeled section and date fields. Never derive level from number."""
    subject = root.attrib["id"]
    source = "api-" + subject
    for c in root.findall("course"):
        fact = _course(c, subject, source)
        yield "courses", fact
        for sec in c.findall("section"):
            links, flags = _codes(sec)
            for idx, m in enumerate(sec.findall("meeting") or [ET.Element("meeting")], 1):
                day = _value(m, "daysOfTheWeek")
                start = _value(m, "start")
                first, last, basis = _dates(sec, m)
                building = _value(m, "buildingName")
                building = None if building in ("n.a.", "Location Pending", "TBA") else building
                room = _value(m, "roomNumber")
                if room in ("n.a.", "TBA", "ARR"):
                    room = None
                item = dict(subject=subject, course=c.get("id"), ref=sec.get("id"),
                            index=idx, section=_value(sec, "sectionNumber"),
                            type=m.find("type").get("code") if m.find("type") is not None else None,
                            type_label=_value(m, "type"),
                            first=first, last=last, date_basis=basis,
                            start=_clock(start), end=_clock(_value(m, "end")),
                            days=day if day != "n.a." else None, building=building, room=room,
                            source_key=source, status_code=_value(sec, "sectionStatusCode"),
                            part_of_term=_value(sec, "partOfTerm"), section_credits=_value(sec, "creditHours"),
                            co_requests=links, section_flags=flags)
                complete = item["days"] and item["start"] and item["end"]
                item["clock_status"] = "fixed" if complete else "arranged" if start == "ARRANGED" else "unknown"
                yield "meetings", item


def _caltech_column(page, column):
    return sorted((round(s["origin"][1], 1), s["text"].strip())
                  for block in page.get_text("dict")["blocks"] if "lines" in block
                  for line in block["lines"] for s in line["spans"]
                  if s["text"].strip() and s["origin"][1] > 132 and abs(s["origin"][0] - column) < .5)


def caltech_rows(pdf, sources, version):
    """Only the registrar's 118-page November layout. Stop on layout drift."""
    import pymupdf
    checksum = sha256(pdf).hexdigest()
    doc = pymupdf.open(stream=pdf, filetype="pdf")
    if (len(doc) != 118 or "13-Nov-2026" not in doc[0].get_text() or
            checksum != "61a79bbd03f80cf821c068dffd282c4dd26391a4338d2a89beaf92b48f4b7ee4"):
        raise ValueError("Recheck the Caltech PDF layout and publication date")
    facts, groups = {}, defaultdict(dict)
    ignored = Counter()
    for p in list(doc)[2:]:
        page = p.number + 1
        source = "p" + str(page)
        sources[source] = dict(url=f"{CAL}#page={page}", edition="FA 2026-27 · 13-Nov-2026",
                               scope=f"Course Offering / Section / Days-Time / Location p. {page}",
                               extracted=version, sha256=checksum)
        courses, units, sections, times, places = [_caltech_column(p, x) for x in (30, 127.5, 403, 536, 641)]
        if not courses or len(units) != len(courses):
            raise ValueError(f"Caltech course columns changed p. {page}")
        for y, when in times:
            cy, code = max(row for row in courses if row[0] <= y + 2.5)
            sy, section = max(row for row in sections if row[0] <= y + .5)
            if not section.isdecimal():
                # One non-numeric report annotation on p. 58 does not identify a section.
                if (page, sy, when) != (58, 307.8, "A"):
                    raise ValueError(f"Unresolved section p. {page} at {y}")
                ignored["non_section_annotation"] += 1
                continue
            if sy + 2.5 < cy:
                raise ValueError("Unexpected course/section offset")
            match = re.fullmatch(r"([A-Za-z/]+)\s*(\d{3}[A-Za-z]*)", code)
            if not match:
                raise ValueError("Unexpected Caltech course identifier")
            subject, number = match.groups()
            course = subject + " " + number
            unit = min(units, key=lambda x: abs(x[0] - cy))[1]
            if course not in facts:
                facts[course] = dict(subject=subject, course=course, nominal_credits=unit,
                                     source_key=source, course_flags=["multi_subject"] if "/" in subject else [],
                                     cross_list=[], components=[])
            location = " ".join(txt for a, txt in places if y - .4 <= a < y + 10)
            if not location:
                raise ValueError("Missing Caltech location column")
            key = when, location
            group = groups[course, section]
            if key in group:
                ignored["repeated_listing"] += 1
                continue
            m = re.fullmatch(r"(OM,)?(?:(A)|([MTWRFSU]+) (\d\d:\d\d) - (\d\d:\d\d))", when)
            if not m:
                raise ValueError("Unexpected Caltech meeting")
            org, arranged, days, start, end = m.groups()
            place = location.rsplit(" ", 1)
            if location == "A":
                building, room = None, None
            elif location == "House Music":
                building, room = location, None
            else:
                building, room = place[-1], place[0] if len(place) == 2 else None
            group[key] = dict(subject=subject, course=course, section=section, ref=course + "-" + section,
                              index=len(group)+1, type="OM" if org else None, days=days, start=start, end=end,
                              building=building, room=room, source_key=source,
                              clock_status="organizational" if org else "arranged" if arranged else "fixed",
                              co_requests=[], section_flags=[])
    if sum(len(g) for g in groups.values()) + sum(ignored.values()) != 2908:
        raise ValueError("Caltech meeting count differs, inspect new layout")
    return (list(facts.values()), [r for g in groups.values() for r in g.values()], dict(ignored))


def _retain(text):
    # Only structured evidence survives. Never persist free text, names or contacts.
    patterns = [
        r"\b\d+(?:\.\d+)?(?:\s+(?:or|to|and)\s+\d+(?:\.\d+)?)?\s+(?:undergraduate|graduate)\s+hours?\b",
        r"\bno (?:undergraduate|graduate) credit\b",
        r"\brestricted to (?:undergraduate|graduate) - urbana-champaign",
        r"\bnot intended for (?:undergraduate|graduate) - urbana-champaign",
        r"\bmust enroll concurrently in [A-Z]{2,8} \d{3}[A-Z]? \d{5}",
        (r"\b(?:students )?must (?:also )?(?:register|enroll) (?:for|in) (?:one |a |an )?"
         r"(?:lecture|lab(?:oratory)?(?:-discussion)?|discussion|quiz|recitation)(?: section)? and "
         r"(?:one |a |an )?(?:lecture|lab(?:oratory)?(?:-discussion)?|discussion|quiz|recitation)(?: section)?\b"),
        r"\bsame as [A-Z]{2,8} \d{3}[A-Z]?(?:(?:, | and |, and )[A-Z]{2,8} \d{3}[A-Z]?)*",
    ]
    return "; ".join(m.group(0) for p in patterns for m in re.finditer(p, text or "", re.I))


def reduce_xml(blob):
    root = ET.fromstring(blob)
    if root.find("cascadingCourses") is None:
        raise ValueError("Not a cascading subject")
    result = ET.Element("subject", id=root.attrib["id"])
    for c in root.findall("cascadingCourses/cascadingCourse"):
        rec = ET.SubElement(result, "course", id=c.attrib["id"])
        for t in c:
            if t.tag in ("courseSectionInformation", "classScheduleInformation",
                         "sectionCappArea", "sectionRegistrationNotes"):
                ET.SubElement(rec, t.tag).text = _retain(t.text)
            if t.tag == "creditHours":
                ET.SubElement(rec, t.tag).text = t.text
        for s in c.findall("detailedSections/detailedSection"):
            sec = ET.SubElement(rec, "section", id=s.attrib["id"])
            for t in s:
                if t.tag in ("sectionNumber", "creditHours", "statusCode", "partOfTerm",
                             "sectionStatusCode", "startDate", "endDate"):
                    ET.SubElement(sec, t.tag).text = t.text
                elif t.tag in ("sectionNotes", "sectionCoRequest", "sectionText", "sectionCappArea",
                               "sectionRegistrationNotes", "specialApproval"):
                    ET.SubElement(sec, t.tag).text = _retain(t.text)
            for m in s.findall("meetings/meeting"):
                meet = ET.SubElement(sec, "meeting", id=m.attrib["id"])
                for t in m:
                    if t.tag in ("start", "end", "daysOfTheWeek", "roomNumber",
                                 "buildingName", "type", "meetingDateRange"):
                        meet.append(t)
    return ET.tostring(result, encoding="utf-8")


def room_rows(school_id, table):
    """Room identifiers are not section caps. Keep unclear mappings distinct."""
    if school_id == "illinois.edu":
        if table[0][:4] != ["Building Name", "Building Code", "Room Number", "Room Capacity"]:
            raise ValueError("Check Illinois room table")
        for location, _, room, cap, kind in table[1:]:
            yield dict(building=location, room=room, capacity=int(cap), kind=kind, source_key="rooms")
        return
    if school_id != "caltech.edu" or table[0][:3] != ["BUILDING", "ROOM", "CAPACITY"]:
        raise ValueError("Unknown room table")
    # Registrar abbreviation key and unambiguous room labels only. In particular,
    # Beckman Auditorium and the Beckman Institute Auditorium are separate rooms.
    keys = {"Arms": "ARM", "Baxter": "BAX", "Bridge": "BRG", "Cahill": "CHL", "Dabney": "DAB",
            "Guggenheim": "GUG", "Kerckhoff": "KRK", "Moore": "MRE", "Mudd, South": "SMD",
            "Noyes": "NYS", "Spalding Lab": "SPL"}
    for location, room, cap, *_ in table[1:]:
        if location == "Spalding Lab" and room == "Auditorium, Room 106":
            room = "106"
        if location == "Cahill" and room == "Hameetman Auditorium":
            room = "Hameetman Aud"
        yield dict(building=keys.get(location, location), room=room or location,
                   capacity=int(cap) if cap.isdecimal() else None, kind="directory",
                   features=None if cap.isdecimal() else "range " + cap, source_key="rooms")


def _subjects(blob):
    subjects = [s.attrib["id"] for s in ET.fromstring(blob).findall("subjects/subject")]
    if not subjects or len(subjects) != len(set(subjects)) or any(
            not re.fullmatch(r"[A-Z0-9]{1,10}", s) for s in subjects):
        raise ValueError("Unexpected subject index")
    return subjects


def rebuild(school, cache, dest, version, *, pdf=None):
    data = json.loads((cache / "rooms.json").read_text("utf8"))
    room_source = IL_ROOMS if school == "illinois.edu" else CAL_ROOMS
    if data["url"] != room_source:
        raise ValueError("Wrong room source")
    sources = {"rooms": dict(url=room_source, extracted=version, edition="网页未标适用学期",
                             scope="General Assignment Classroom Capacities by Building"
                             if school == "illinois.edu" else "Directory / auditoriums")}
    rooms = list(room_rows(school, data["tables"][0]))
    datasets = {"rooms": rooms, "meetings": [], "courses": []}
    if school == "caltech.edu":
        courses, meetings, omitted = caltech_rows(pdf or (cache / "schedule.pdf").read_bytes(),
                                                   sources, version)
        datasets.update(courses=courses, meetings=meetings)
        return pack(dest, school, version, sources, datasets, credit_split=False, omitted=omitted,
                    guide=CAL_GUIDE, scope="FA 2026–27 课程表，混合层次，PDF 不含逐班授课起止日")
    index = (cache / "index.xml").read_bytes()
    sources["index"] = dict(url=IL + ".xml", extracted=version, edition="Fall 2026",
                            scope="Course Explorer subject list", sha256=sha256(index).hexdigest())
    subjects = _subjects(index)
    missing = []
    for subject in subjects:
        xml = cache / (subject + ".xml")
        if not xml.exists():
            missing.append(subject)
            continue
        attrs = json.loads(xml.with_suffix(".json").read_text("utf8"))
        root = ET.fromstring(xml.read_bytes())
        if root.get("id") != subject or attrs["url"] != IL + "/" + subject + ".xml?mode=cascade":
            raise ValueError("Cached subject or URL differs")
        sources["api-" + subject] = dict(url=attrs["url"], sha256=attrs["sha256"],
                                        edition="Fall 2026", extracted=attrs["retrieved"][:10],
                                        scope="Course Explorer / cascadingCourses, detailedSections, meetings")
        for kind, row in illinois_rows(root):
            datasets[kind].append(row)
    return pack(dest, school, version, sources, datasets, missing_subjects=missing,
                published_subjects=len(subjects), guide=API_GUIDE, credit_split=True,
                scope="Urbana-Champaign Course Explorer 2026 秋公开课表，含多个层次、线上及异地条目")


def _public(url):
    request = Request(url, headers={"User-Agent": "University timetable research/1.0"})
    with urlopen(request, timeout=35) as response:
        return response.read()


def fetch(school, cache):
    """Optional serial acquisition from a fixed list of public institutional URLs."""
    from bs4 import BeautifulSoup
    room_url = IL_ROOMS if school == "illinois.edu" else CAL_ROOMS
    room_file = cache / "rooms.json"
    if not room_file.exists():
        doc = BeautifulSoup(_public(room_url), "html.parser")
        table = [[" ".join(cell.get_text(" ", strip=True).split()) for cell in row.select("th,td")]
                 for row in doc.select_one("table").select("tr")]
        if school == "caltech.edu":
            table = [r[:3] for r in table]
        room_file.write_text(json.dumps({"url": room_url, "tables": [[r for r in table if any(r)]]}),
                             encoding="utf8")
    if school == "caltech.edu":
        target = cache / "schedule.pdf"
        if not target.exists():
            return _public(CAL)
        return
    index = cache / "index.xml"
    if not index.exists():
        index.write_bytes(_public(IL + ".xml"))
    for topic in _subjects(index.read_bytes()):
        path = cache / (topic + ".xml")
        if path.exists() and path.with_suffix(".json").exists():
            continue
        time.sleep(1)
        url = IL + "/" + topic + ".xml?mode=cascade"
        blob = _public(url)
        stripped = reduce_xml(blob)
        stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
        path.with_suffix(".json").write_text(json.dumps({"retrieved": stamp, "url": url,
                                                         "sha256": sha256(blob).hexdigest()}), encoding="utf8")
        path.write_bytes(stripped)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("school", choices=("caltech.edu", "illinois.edu"))
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--dest", type=Path, required=True)
    parser.add_argument("--version", type=date.fromisoformat, required=True)
    parser.add_argument("--fetch", action="store_true", help="Download public registrar sources")
    args = parser.parse_args()
    if (args.dest / args.school).exists():
        parser.error("Use a new output directory to preserve previous snapshots")
    pdf = None
    if args.fetch:
        args.cache.mkdir(exist_ok=True, parents=True)
        pdf = fetch(args.school, args.cache)
    rebuild(args.school, args.cache, args.dest, args.version.isoformat(), pdf=pdf)


if __name__ == "__main__":
    main()
