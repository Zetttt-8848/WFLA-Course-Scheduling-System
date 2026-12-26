"""Download only three public UCLA department tables. Discard personnel columns in memory."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from pathlib import Path
import re
from time import sleep
from urllib.request import urlopen

from ...model import digest, packed, write_rows
from ...verify import require

SCHOOL = "ucla.edu"
REVIEW = "2026-12-26"
TERM = "2026-27"
VERSION = "westwood-clock-v1"
TABLES = {key: "https://www.math.ucla.edu/ugrad/tentschedule-" + key for key in ("lower", "upper", "pic")}
TERMS = {"26F": "2026-fall", "27W": "2027-winter", "27S": "2027-spring"}
PIC_ALIASES = {
    "scope": "Program in Computing, prefix normalization only",
    "department": "https://www.pic.ucla.edu/schedule.html",
    "registrar": "https://registrar.ucla.edu/faculty-staff/courses-and-programs/department-and-subject-area-codes",
    "registrar_index_line": 252,
    "explicit_example": "https://casb.ucla.edu/wp-content/uploads/sites/12/2024/07/"
                        "2024-CASB-Orientation-Packet-Freshmen_7_15_24-2.pdf#page=8",
    "example": ["PIC 10A", "COMPTNG 10A"], "reviewed": REVIEW, "method": "index_review",
    "source_sha256": None}
TIME = r"((?:[1-9]|1[0-2]):[0-5][0-9] [AP]M)"
DAY = r"(MWF|MW|M|T|W|R|F|VAR)"
PATTERN = re.compile(r"Sec\. ([1-9]\d*) : " + TIME + " - " + TIME + " " + DAY)


def cell(value):
    field = " ".join(value.split(",", 1)[0].split())
    if field == "Cancelled":
        return {"state": "cancelled", "section": None, "days": None, "start": None, "end": None}
    found = PATTERN.fullmatch(field)
    require(found is not None, "review unfamiliar timing syntax")
    sec, start, end, days = found.groups()
    if days == "VAR":
        require(start == end == "12:00 AM", "review variable schedule")
        return {"state": "variable", "section": sec, "days": None, "start": None, "end": None}

    def clock(s):
        at, period = s.split(" ")
        hour, minute = at.split(":")
        return f"{int(hour) % 12 + (12 if period == 'PM' else 0):02d}:{minute}"

    start, end = clock(start), clock(end)
    require(start < end, "invalid interval")
    return {"state": "timed", "section": sec, "days": days, "start": start, "end": end}


def project(raw, key, checked):
    from lxml import html

    def text(element):
        return " ".join(element.text_content().split())

    page = html.fromstring(raw)
    require([text(x) for x in page.xpath("//h3")] ==
            ["UCLA DEPARTMENT OF MATHEMATICS SCHEDULE FOR 2026-2027"], "unexpected academic year")
    rows, headings, pairs = [], [], []
    for n, group in enumerate(page.xpath('//div[@class="view-grouping"]'), 1):
        heading, = group.xpath('./div[@class="view-grouping-header"]')
        label = text(heading).split(" -- ")[0]
        match = re.fullmatch(r"(PIC|Math) ([A-Z]*\d+[A-Z]*)", label)
        require(match and (match[1] == "PIC") == (key == "pic") and label not in headings, "unexpected subject")
        headings.append(label)
        code = ("COMPTNG " if key == "pic" else "MATH ") + match[2]
        for i, table in enumerate(group.xpath(".//table"), 1):
            title, = table.xpath("./caption")
            short = text(title)
            require(short in TERMS and (label, short) not in pairs, "unexpected term")
            pairs.append((label, short))
            for j, node in enumerate(table.xpath("./tbody/tr"), 1):
                part, = node.xpath("./td")
                rows.append({"heading": n, "table": i, "row": j, "label": label, "course": code,
                             "term_code": short, **cell(text(part))})
    require(len(rows) == len(page.xpath("//td")) and len(pairs) == len(page.xpath("//table")) and rows,
            "missed or unexpected table")
    return {"key": key, "source": TABLES[key], "source_sha256": digest(raw), "retrieved": checked,
            "headings": headings, "tables": len(pairs), "rows": rows}


def download():
    for i, (key, url) in enumerate(TABLES.items()):
        if i:
            sleep(2)
        with urlopen(url, timeout=25) as response:
            require(response.url == url, "unexpected redirect")
            raw = response.read(1_500_001)
        require(len(raw) < 1_500_001, "page too large")
        yield project(raw, key, datetime.now(timezone.utc).isoformat(timespec="seconds"))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--fetch", action="store_true", required=True)
    cli.add_argument("--out", type=Path, required=True)
    args = cli.parse_args()
    require(not args.out.exists(), "choose a fresh folder")
    pages = list(download())
    args.out.mkdir(parents=True)
    write_rows(args.out / "tables.jsonl", pages)
    print(packed({p["key"]: len(p["rows"]) for p in pages}))
