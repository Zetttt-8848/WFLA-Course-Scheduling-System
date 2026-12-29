"""Read only the dated public WebSOC class pages. Do not persist the source HTML."""
from __future__ import annotations

import argparse
from html.parser import HTMLParser
from pathlib import Path
import re
from time import sleep
from urllib.request import Request, urlopen

from . import irvine as model
from .irvine import require


def compact(value):
    return " ".join(value.split())


class TableText(HTMLParser):
    """Flatten table rows while preserving empty cells and split instructor names."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows = []
        self.stack = []

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.stack.append([])
        elif tag in ("td", "th") and self.stack:
            self.stack[-1].append([])
        elif tag in ("br", "p"):
            self.handle_data(" ")

    def handle_endtag(self, tag):
        if tag == "tr" and self.stack:
            fields = self.stack.pop()
            self.rows.append(" | ".join(compact("".join(v)) for v in fields))

    def handle_data(self, text):
        if self.stack and self.stack[-1]:
            self.stack[-1][-1].append(text)


def tablet(body):
    if not re.search(r"<tr[\s>]", body, flags=re.I):
        return [compact(v.replace("\t", " | ")) for v in body.splitlines()]
    parser = TableText()
    parser.feed(body)
    parser.close()
    return parser.rows


def index(lines):
    sizes = []
    for line in lines:
        # Only printed labels, in source order. The directory may list one subject twice.
        occurrences = re.findall(r"\b([0-9]+)\s+class(?:es)?\b", line)
        sizes.extend(map(int, occurrences))
    require(len(sizes) == 124, "Changed course directory or invalid text extraction")
    return sizes


def scan(lines, name, total, cse_codes=frozenset()):
    """Identify each section and its undirected 'same as' neighborhood in print order."""
    records = []
    course, header = None, None
    for raw in lines:
        line = compact(raw).strip("| ")
        if not line:
            continue
        title = re.match(r"^CSE\s+([0-9]+[A-Z]*)\b", line)
        if title:
            course = title.group(1)
        if re.match(r"Code\s*\|\s*Type\s*\|", line):
            header = [s.strip() for s in line.split("|")]
            require(header[8:12] == ["Max", "Enr", "WL", "Req"] and header[-1] == "Status",
                    "Unexpected WebSOC class columns")
        elif re.match(r"^\d{5}\s*\|", line):
            require(header is not None, "Header required before the first code")
            records.append([course, len(header), line, []])
        elif records:
            if "same as " in line:
                require(not records[-1][3], "Duplicate alias notice")
                records[-1][3] = sorted(map(int, re.findall(r"\b\d{5}\b", line.split("same as ", 1)[1])))
            elif records[-1][2].count("|") < records[-1][1] - 1:
                records[-1][2] += " " + raw
    require(total == len(records), "Directory and printed class counts differ")
    # Ignore courses outside CSE except their expressly stated shared aliases.
    rows = []
    for course, size, text, peers in records:
        if name not in model.CSE and cse_codes.isdisjoint(peers):
            continue
        parts = [compact(v) for v in text.split("|")]
        require(len(parts) == size and peers, "Malformed selected class or missing aliases")
        maximum, enrollment, queue, requests = parts[8:12]
        own, combined = map(int, enrollment.split("/"))
        rows.append([int(parts[0]), course if name in model.CSE else None, parts[1], int(maximum),
                     own, combined, None if queue.lower() == "n/a" else int(queue), int(requests),
                     peers, parts[-1]])
    rows.sort(key=lambda x: x[0])
    return dict(advertised=total, scanned=len(records), rows=rows)


def read_source(day, page, directory):
    if directory is not None:
        folder = directory / day
        file = folder / (page or "index")
        if file.with_suffix(".txt").is_file():
            return tablet(file.with_suffix(".txt").read_text("utf8"))
        return tablet(file.with_suffix(".html").read_text(encoding="utf8", errors="replace"))
    location = model.uri(day) + (page + ".html" if page else "")
    request = Request(location, headers={"User-Agent": "UCI-public-archive-verification/1.0"})
    sleep(1.0)
    with urlopen(request, timeout=45) as r:
        require(r.geturl() == location, "Unexpected archive redirect")
        body = r.read().decode(r.headers.get_content_charset() or "utf8", errors="replace")
    return tablet(body)


def capture(day, directory):
    counts = index(read_source(day, "", directory))
    tables = {}
    cse_codes = set()
    for page, position in model.OFFSETS.items():
        tables[page] = scan(read_source(day, page, directory), page, counts[position], cse_codes)
        if page in model.CSE:
            cse_codes.update(x[0] for x in tables[page]["rows"])
    return dict(directory=model.uri(day), index=counts, pages=tables)


def check(directory):
    archive = model.load()
    for day, saved in zip(model.DATES, archive["observations"], strict=True):
        computed = model.snapshot(capture(day, directory), day)
        require(computed == saved, f"Changed observation on {day}")
        print(day, computed["selected_digest"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--directory", type=Path, help="Local unmodified HTML or table text")
    group.add_argument("--fetch", action="store_true", help="Read only the 28 public archive pages")
    check(parser.parse_args().directory)
