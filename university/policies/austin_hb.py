"""Fall 2026 UT Austin HB 2504 coursework-document index, P87.

Reads public term, code, registration number, and syllabus link only; no CV, survey,
instructor, or syllabus text is retained. Requery is always explicit.
"""
from __future__ import annotations

from collections import Counter
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import time
import urllib.parse
import urllib.request
import urllib.robotparser

from . import austin_neuro

INDEX = "https://utdirect.utexas.edu/apps/student/coursedocs/nlogon/"
PROVOST = "https://provost.utexas.edu/finance-reporting-compliance/hb2504/"
COURSES = tuple(austin_neuro.COUNTS)
REVIEW = ("E S 277K", "GRG 401C", "SDS 320E")
MANIFEST = Path(__file__).with_name("austin_hb_manifest.json")
DOC_URL = re.compile(r"https://utdirect\.utexas\.edu/apps/student/coursedocs/courses/nlogon/download/[0-9]+/")
OTHER_URL = re.compile(r"https://utexas\.simplesyllabus\.com/doc/[A-Za-z0-9_-]+")


def query(course, *, unique=""):
    """Construct the GET parameters shown by the official public search form."""
    if course not in COURSES + REVIEW or (unique and not re.fullmatch(r"[0-9]{5}", unique)):
        raise ValueError("Unreviewed course or number")
    dept, number = course.rsplit(" ", 1)
    params = dict(year="2026", semester="9", department=dept.ljust(3), course_number=number,
                  course_title="", unique=unique, csn="", instructor_first="", instructor_last="",
                  course_type="In Residence", search="")
    return INDEX + "?" + urllib.parse.urlencode(params)


class _Syllabi(HTMLParser):
    """Keep only term/course/unique from each row and the seventh column's URL."""

    def __init__(self, course):
        super().__init__(convert_charrefs=True)
        self.course = course
        self.line = 0
        self.body = False
        self.cell = 0
        self.active = False
        self.entries = []
        self.ignored = 0
        self.headers = []
        self.is_header = False

    def handle_starttag(self, tag, attrs):
        if tag == "th":
            self.is_header = True
            self.headers.append("")
        if tag == "tbody":
            self.body = True
        if self.body and tag == "tr":
            self.fields = ["", "", ""]
            self.links = []
            self.line += 1
            self.cell = 0
        if self.body and tag == "td":
            self.cell += 1
            self.active = True
        if self.active and self.cell == 7 and tag == "a":
            href = dict(attrs).get("href")
            if href:
                self.links.append(urllib.parse.urljoin(INDEX, href))

    def handle_data(self, value):
        if self.is_header:
            self.headers[-1] += value
        if self.active and 1 <= self.cell <= 3:
            self.fields[self.cell-1] += " " + value

    def handle_endtag(self, tag):
        if tag == "th":
            self.is_header = False
        if tag == "tbody":
            self.body = False
        if tag == "td":
            self.active = False
        if tag == "tr" and self.body:
            if self.cell != 8:
                raise ValueError("Unexpected record length")
            term, course, unique = (" ".join(value.split()) for value in self.fields)
            if (term, course) != ("2026 Fall", self.course):
                self.ignored += 1
                return
            if not re.fullmatch(r"[0-9]{5}", unique) or len(self.links) != 1:
                raise ValueError("Unexpected unique number or document count")
            href = self.links[0]
            if DOC_URL.fullmatch(href):
                kind = "ut_document"
            elif OTHER_URL.fullmatch(href):
                kind = "simple_syllabus"
            else:
                raise ValueError("Unapproved target in syllabus column")
            self.entries.append(dict(unique=unique, course=course, term="2026-fall", url=href,
                                     kind=kind, line=self.line))


def parse(course, html):
    reader = _Syllabi(course)
    reader.feed(html)
    reader.close()
    columns = [t.strip().lower() for t in reader.headers]
    if (columns[:3] != ["semester", "course", "unique"] or columns[6:7] != ["syllabus"]
            or not reader.entries or reader.ignored + len(reader.entries) != reader.line
            or len(reader.entries) != len({r["unique"] for r in reader.entries})):
        raise ValueError("Unexpected HB 2504 table, empty search, or duplicate numbers")
    return reader.entries


def serialize(records):
    ordered = sorted(records, key=lambda r: (r["course"], r["line"]))
    return b"".join((json.dumps(r, sort_keys=True, separators=(",", ":")) + "\n").encode() for r in ordered)


def download_index():
    """One visible search per course. No document, CV or survey is fetched."""
    robots = urllib.robotparser.RobotFileParser(urllib.parse.urljoin(INDEX, "/robots.txt"))
    robots.read()
    collected = []
    for course in COURSES + REVIEW:
        uri = query(course)
        if not robots.can_fetch("*", uri):
            raise ValueError("Search not permitted by robots")
        if collected:
            time.sleep(max(4.2, robots.crawl_delay("*") or 0))
        with urllib.request.urlopen(uri, timeout=100) as response:
            if (response.status != 200 or response.url != uri
                    or response.headers.get_content_type() != "text/html"):
                raise ValueError("Unrecognized or restricted public response")
            body = response.read(9_000_000)
            if len(body) >= 9_000_000:
                raise ValueError("Unexpected page size")
            collected.extend(parse(course, body.decode("utf-8")))
    return collected


def sections(path):
    data = Path(path).read_bytes()
    if sha256(data).hexdigest() != manifest()["projection_sha256"]:
        raise ValueError("Changed HB 2504 snapshot; review separately")
    return [json.loads(s) for s in data.splitlines()]


def compare(rows, docs, *, courses=COURSES):
    """Outer join by exact course and five digits. Unlisted means unknown."""
    def index(batch):
        result = {}
        for r in batch:
            if r["course"] not in courses:
                continue
            key = (r["course"], r["unique"])
            if key in result:
                raise ValueError("Duplicate join key")
            result[key] = r
        return result
    old, new = index(rows), index(docs)
    for key in sorted(old.keys() | new.keys()):
        p, d = old.get(key), new.get(key)
        yield dict(course=key[0], unique=key[1], print_row=p, document=d,
                   status="both" if p and d else "print_only" if p else "document_only",
                   enrollment_open=None, cancelled=None, available_seats=None)


def statistics(rows, docs):
    data, records = list(rows), list(docs)
    matched = list(compare(data, records))
    scope = [r for r in records if r["course"] in COURSES]
    return dict(
        index_rows=len(records), core_rows=len(scope), core_urls=len({r["url"] for r in scope}),
        core_url_types=dict(Counter(k for k, u in {(r["kind"], r["url"]) for r in scope})),
        core_status=dict(Counter(r["status"] for r in matched)),
        course_status={course: dict(Counter(r["status"] for r in matched if r["course"] == course))
                       for course in COURSES},
        review_status={course: dict(Counter(r["status"] for r in compare(data, records, courses=(course,))))
                       for course in REVIEW},
        cancelled_numbers=None, actual_program_requests=None,
    )


def manifest():
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def summary():
    return manifest()["statistics"]


def progress_rows():
    yield dict(school_id="utexas.edu", term="2026-fall", scenario_id="ut_hb2504_coverage",
               run_id="austin-hb-p87-20261226", evidence_type="real_partial",
               artifact_path="university/policies/AUSTIN_HB.md", status="reference_only",
               blocker="document_index_does_not_confirm_filled_open_or_cancelled_sections", coverage=summary())


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch-index", type=Path)
    args = parser.parse_args()
    if args.fetch_index:
        if args.fetch_index.exists():
            parser.error("Choose a new private file")
        content = serialize(download_index())
        key = sha256(content).hexdigest()
        with args.fetch_index.open("xb") as target:
            target.write(content)
        if key != manifest()["projection_sha256"]:
            raise SystemExit("The public page changed. Local copy is a separate version and was not joined.")
    print(json.dumps(summary(), indent=2))
