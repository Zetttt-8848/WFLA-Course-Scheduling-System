"""Read aggregate-eligible WebSOC fields from the Spring 2014 archive.

All personal labels, free-text comments and textbook information stay out of
the data model. Empty, incompatible or shifted rows stop the comparison.
"""
from __future__ import annotations

from pathlib import Path
import re
from typing import NamedTuple

from ...campus.protocol import digest
from ..relocations.review import read, require
from ..request_supply import irvine
from ..request_supply.irvine_websoc import compact, read_source, tablet

HERE = Path(__file__).resolve().parent
INDEX = "e9ae7945f285de6fc7e37c4bde68254a58867790b3137da4b952f530e03e2075"
CATALOGUE = "https://catalogue.uci.edu/previouseditions/2013-14/pdf/2013-14.pdf"
CATALOGUE_SHA = "bcd7e2af3033b094a0b02090f92f80d2a85101947c46f6367e17f29672aa3603"
HEAD = "Code Type Sec Units Instructor Time Place Final Max Enr WL Req".split()
TAIL = "Rstr Textbooks Web Status".split()
TOKEN = re.compile(r"[A-Za-z]{0,4}([0-9]{1,4})[A-Za-z0-9]{0,5}")
CLOCK = re.compile(r"(?:(?:M|Tu|W|Th|F|Sa|Su){1,7})\s+[0-9]{1,2}:[0-9]{2}[ap]?\s*-\s*[0-9]{1,2}:[0-9]{2}[ap]?")
CODE = re.compile(r"^[0-9]{5}\s*\|")
ROW_HEAD = re.compile(r"^Code\s*\|\s*Type\s*\|")
SAME = re.compile(r"^\(\s*same as\s+", re.I)


class Page(NamedTuple):
    ordinal: int
    unit: str
    subject: str
    abbreviation: str
    may_count: int
    stem: str


class Listing(NamedTuple):
    page: int
    token: str
    code: str
    kind: str
    section: str
    units: str
    clock: str
    place: str
    cap: int
    own: int
    combined: int | None
    queue: int | None
    switched_off: int | None
    requests: int
    reserved: int | None
    limit: str
    status: str
    peers: tuple[str, ...]

    @property
    def division(self):
        number = int(TOKEN.fullmatch(self.token)[1])
        if self.page == directory_slot("CampRec_85"):
            require(self.units == "0" and self.kind == "Act", "Recheck the noncredit page")
            return "recreation"
        require(number > 0, "Unknown course number")
        return "lower" if number <= 99 else "upper" if number <= 199 else "other"

    @property
    def undergraduate(self):
        return self.division in {"lower", "upper"}

    @property
    def key(self):
        return tuple(sorted((*self.peers, self.code)))


def directory():
    rows = read(HERE / "directory.json")
    require(digest(rows) == INDEX, "Spring directory changed")
    pages = tuple(Page(*v) for v in rows)
    require([p.ordinal for p in pages] == list(range(1, len(pages)+1))
            and len({p.stem for p in pages}) == len(pages)
            and all(re.fullmatch(r"[A-Za-z0-9_]+_\d\d", p.stem) for p in pages),
            "Each directory label needs its own official page")
    return pages


PAGES = directory()
POSITIONS = {page.stem: page.ordinal for page in PAGES}


def directory_slot(stem):
    return POSITIONS[stem]


def sizes(lines, pages=PAGES):
    """Require the ordered school and subject labels as well as the margins."""
    seen = []
    unit = None
    units = {p.unit for p in pages}
    for text in lines:
        line = compact(text.replace("|", " "))
        if line in units:
            unit = line
            continue
        total = re.search(r"^(.+?)\s+([0-9]+) class(?:es)?$", line)
        if total is None:
            continue
        require(len(seen) < len(pages), "New subject in the quarterly index")
        page = pages[len(seen)]
        labels = {page.subject + " (" + page.abbreviation + ")"}
        if page.subject == page.abbreviation:
            labels.add(page.subject)
        require(page.unit == unit and total[1] in labels, "Index order or printed headings changed")
        seen.append(int(total[2]))
    require(len(seen) == len(pages), "Missing subject in quarterly index")
    return seen


def integer(text):
    require(re.fullmatch(r"[0-9]+", text) is not None, "Expected a non-negative count")
    return int(text)


def optional(text):
    return None if text is None or text.lower() == "n/a" else integer(text)


def parse(cells, page, token):
    # The earlier snapshots have a separate new-student seat column.
    code, kind, sec, units, _, clock, place, _, cap, count, wl, req, *tail = cells
    reserved = optional(tail.pop(0)) if len(tail) == 5 else None
    off = re.fullmatch(r"off\(([0-9]+)\)", wl)
    limit, _, _, status = tail
    values = count.split("/")
    require(1 <= len(values) <= 2, "Bad section / combined enrollment")
    require(re.fullmatch(r"[0-9]{5}", code) and re.fullmatch(r"[A-Za-z]{2,6}", kind)
            and sec and units and status in {"OPEN", "FULL", "Waitl", "NewOnly"},
            "Unknown class code, type or status")
    require(not limit or re.fullmatch(r"[A-Z](?: (?:and|or) [A-Z])*", limit),
            "Unknown restriction syntax")
    require(clock and place and "@" not in place + clock, "Missing or invalid location or clock")
    return Listing(page.ordinal, token, code, kind, sec, units, clock, place,
                   integer(cap), integer(values[0].strip()),
                   integer(values[1].strip()) if len(values) == 2 else None,
                   None if off else optional(wl), int(off[1]) if off else None,
                   integer(req), reserved, limit, status, ())


def scan(lines, page, count, with_nor):
    """Only structured parenthetical notes following a listing can create links."""
    header = HEAD + (["Nor"] if with_nor else []) + TAIL
    # Match the *whole* subject abbreviation, including digits, slash and &.
    title = re.compile(r"^" + re.escape(page.abbreviation) + r"\s+(\S+)\s+(.+)")
    items, pending, reading, ticket = [], [], None, False
    src = iter(lines)
    for raw in src:
        text = compact(raw)
        label = text.strip(" |")
        if ROW_HEAD.match(text):
            require([compact(v) for v in text.split("|")] == header,
                    "Unexpected WebSOC header or archive date")
            require(len(pending) == 1, f"Check heading at {page.stem}, row {len(items)+1}")
            reading, pending, ticket = pending[0], [], False
        elif CODE.match(text):
            require(reading is not None and not pending, "Class outside of a course block")
            while text.count("|") < len(header)-1:
                part = next(src, "")
                require(part and not CODE.match(part) and not ROW_HEAD.match(part),
                        "Incomplete class row")
                text += " " + part
            cells = [compact(x) for x in text.split("|")]
            require(len(cells) == len(header), "Unexpected row width")
            items.append(parse(cells, page, reading))
            ticket = True
        elif SAME.match(label):
            require(ticket and items and label.endswith(")"), "Unattached alias note")
            peers = re.findall(r"\b[0-9]{5}\b", label)
            item = items[-1]
            joined = (*item.peers, *peers)
            require(peers and item.code not in joined and len(joined) == len(set(joined)),
                    "Empty, self or duplicate peer")
            items[-1] = item._replace(peers=tuple(sorted(joined)))
        else:
            candidate = title.match(label)
            if not candidate or TOKEN.fullmatch(candidate[1]) is None:
                continue
            if re.match(r"(?:courses?:|is\b|and\b|or\b)", candidate[2], re.I):
                continue
            if not label.endswith((".", ":")) or candidate[2].isupper():
                pending.append(candidate[1])
                ticket = False
    require(not pending and len(items) == count, "Lost title or directory count")
    require(len({r.code for r in items}) == len(items), "Repeated class code")
    for item in items:
        require((item.combined is not None) == bool(item.peers), "Missing same-as notice or combined Enr")
    return items


def source(day, stem, folder):
    if folder is None:
        return read_source(day, stem, None)
    local = Path(folder) / day.replace("-", "") / (stem or "index")
    for ext in (".html", ".txt"):
        path = local.with_suffix(ext)
        if path.is_file():
            return tablet(path.read_text("utf8"))
    raise FileNotFoundError(local)


def capture(day, folder):
    from .independent import second_read
    require(day in irvine.DATES, "Wrong term")
    expected = irvine.load()["observations"][irvine.DATES.index(day)]
    counts = sizes(source(day, "", folder))
    require(digest(counts) == expected["index_digest"], "Directory differs from first review")
    records = []
    for page, n in zip(PAGES, counts, strict=True):
        if day == irvine.DATES[-1]:
            require(n == page.may_count, "Changed May class count")
        lines = source(day, page.stem, folder)
        parsed = scan(lines, page, n, day != irvine.DATES[-1])
        second_read(lines, page, parsed)
        records.extend(parsed)
    require(len(records) == len({r.code for r in records}) == sum(counts),
            "Class code repeated across departments")
    return counts, records
