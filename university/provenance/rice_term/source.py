"""Read Rice's public term report into memory. Keep only fields needed for checks."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
from io import StringIO
import re
from urllib.request import HTTPRedirectHandler, Request, build_opener

from ..relocations.review import require

SCHOOL = "rice.edu"
TERM = "2026-fall"
FORM = "https://courses.rice.edu/courses/swkenrc.main"
URL = ("https://courses.rice.edu/courses/!swkenrc.main?"
       "term=202710&dept=&subj=&coll=&nonav=Y&export=CSV")
HEADER = ("TERM|SCHOOL|DEPARTMENT|SUBJ|COURSE|SECTION|CRN|TITLE|TYPE|CREDITS|INSTRUCTOR NAME(S)|"
          "SECT MAX|SECT ENRL|UG SECT ENRL|UP SECT ENRL|GR SECT ENRL|VS SECT ENRL|VU SECT ENRL|"
          "VG SECT ENRL|XLST GROUP|XLST MAX|XLST ENRL|TTL ENRL|TTL SEATS AVAIL|XLST WITH|"
          "XLST CRN|XLST LEAD DEPT|HAS_SYLLABUS").split("|")
LEVELS = ("UG", "UP", "GR", "VS", "VU", "VG")
LIMIT = 3_000_000


class NoRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError("Redirect from fixed public report. Check access before retrying.")


def fetch():
    """One public GET, with no credentials, retries, cache files or redirects."""
    request = Request(URL, headers={"User-Agent": "WFLA-public-report-check/1.0"})
    with build_opener(NoRedirects).open(request, timeout=45) as reply:
        require(reply.status == 200 and reply.geturl() == URL and reply.headers.get_content_type()
                in {"application/vnd.ms-excel", "text/csv"}, "Check public CSV response")
        body = reply.read(LIMIT+1)
        require(0 < len(body) <= LIMIT, "Unexpected report size")
        return body, dict(url=URL, received_utc=datetime.now(timezone.utc).isoformat(),
                          http_date=reply.headers.get("Date"), bytes=len(body),
                          sha256=sha256(body).hexdigest())


@dataclass(frozen=True)
class Section:
    code: str
    local_max: int | None
    reported: int | None
    levels: tuple[int, ...] | None
    group: str
    shared_max: int | None
    shared_enrolled: int | None
    total: int
    available: int | None
    peers: frozenset[str]
    peer_codes: frozenset[str]


def number(value):
    require(re.fullmatch(r"(?:0|[1-9][0-9]*)", value), "Review nonnegative integer field")
    return int(value)


def cap(value):
    return None if value == "Perm" else number(value)


def parse(body):
    rows = csv.reader(StringIO(body.decode("utf-8-sig"), newline=""), strict=True)
    require(next(rows, None) == HEADER, "Report field or ordering change")
    out = {}
    for row in rows:
        require(len(row) == len(HEADER) and row[0] == "Fall Semester 2026", "Wrong term or row")
        code, ref = " ".join(row[3:6]), row[6]
        require(re.fullmatch(r"[A-Z0-9]{4} [0-9]{3} [A-Z0-9]{3}", code)
                and re.fullmatch(r"1[0-9]{4}", ref) and ref not in out,
                "Duplicate or malformed fall section")
        local = cap(row[11])
        cells = row[12:19]
        require(all(cells) or not any(cells), "Mixed missing and numeric enrollment cells")
        registered = number(cells[0]) if cells[0] else None
        levels = tuple(map(number, cells[1:])) if cells[0] else None
        require(levels is None or sum(levels) == registered, "Level sum differs from section")
        group = row[19]
        if group:
            require(re.fullmatch("[A-Z0-9]{2}", group), "Review pool identifier")
            shared = cap(row[20])
            shared_enrolled = number(row[21]) if row[21] else None
            refs, labels = row[25].split(", "), row[24].split(", ")
            require(len(set(refs)) == len(refs) == len(labels) == len(set(labels))
                    and ref not in refs and code not in labels
                    and all(re.fullmatch(r"1[0-9]{4}", t) for t in refs)
                    and all(re.fullmatch(r"[A-Z0-9]{4} [0-9]{3} [A-Z0-9]{3}", t) for t in labels),
                    "Review peer references")
        else:
            require(not any(row[i] for i in (20, 21, 24, 25)), "Peers without group")
            shared = shared_enrolled = None
            refs, labels = [], []
        total = number(row[22])
        maximum = shared if group else local
        if maximum is None:
            require(row[23] == "N/A", "Unexpected availability with permission marker")
            available = None
        else:
            available = maximum - total
            require(row[23] == str(available), "Availability arithmetic changed")
        out[ref] = Section(code, local, registered, levels, group, shared, shared_enrolled,
                           total, available, frozenset(refs), frozenset(labels))
    require(bool(out), "Empty term report")
    return out
