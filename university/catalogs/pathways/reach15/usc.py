"""Read one school-published USC curriculum from its public program page.

Offline by default. Optional live comparison requests only the program URL, follows
no redirects and saves no response. This module never follows course or media links.
"""
from __future__ import annotations

import argparse
import codecs
import gzip
import html
import json
from pathlib import Path
import re
from urllib.request import HTTPRedirectHandler, Request, build_opener

from ...model import digest, packed, read_json
from ...verify import require

ROOT = Path(__file__).resolve().parent
FACTS = ROOT / "facts.json"
PID = "usc.edu/p/496b5f092f850b2d06ff"
URL = "https://arch.usc.edu/bachelor-of-science-in-architecture-and-inventive-technologies"
KEY = URL.rsplit("/", 1)[-1]
TITLE = "Bachelor of Science in Architecture + Inventive Technologies"
NUMBERS = ("104", "108", "218", "228", "318", "328", "470A", "470B")
ORDINALS = ("ONE", "TWO", "THREE", "FOUR")
MAX_SCAN = 32 * 1024**2
MAX_BLOCK = 160 * 1024
# Digest of the exact serialized object after Angular's five entity substitutions.
PAGE_OBJECT = "8ac1f8872d561810933b1a88b84bea991fd0d73afe87c407eaf229efb6c63e4c"
FACT_DIGEST = "c73bb6d9b9152029e4f9c639a259eebc1db9768ea26b56eebdb6af134c450d32"


def object_from_page(stream, *, slug=KEY, title=TITLE):
    """Bound the search and decode only the public page matching the navigation slug."""
    start = re.compile(rb'<script\b(?=[^>]*\bid="usc-arch-state")(?=[^>]*\btype="application/json")[^>]*>', re.I)
    key = ("&q;" + slug + "&q;:").encode()
    inside = False
    tail = b""
    remaining = MAX_SCAN
    while remaining:
        chunk = stream.read(min(256 * 1024, remaining))
        if not chunk:
            break
        remaining -= len(chunk)
        buf = tail + chunk
        if not inside:
            found = start.search(buf)
            if not found:
                tail = buf[-512:]
                continue
            buf = buf[found.end():]
            inside = True
        pos = buf.find(key)
        stop = buf.find(b"</script")
        require(stop < 0 or 0 <= pos < stop, "USC page slug absent from the state")
        if pos < 0:
            tail = buf[-max(12, len(key)):]
            continue
        raw = buf[pos + len(key):]
        raw += stream.read(min(remaining, max(0, MAX_BLOCK - len(raw))))
        # The last read may end in the middle of an unrelated Unicode character.
        decoded = codecs.getincrementaldecoder("utf-8")().decode(raw[:MAX_BLOCK], final=False)
        text = re.sub(r"&([qsgla]);", lambda m: dict(q='"', s="'", g=">", l="<", a="&")[m[1]], decoded)
        page, end = json.JSONDecoder().raw_decode(text)
        require(page["title"] == title and isinstance(page["blocks"], dict), "unexpected school program")
        return page, digest(text[:end].encode("utf-8"))
    raise ValueError("program not found inside the bounded source")


def visible(value):
    return " ".join(html.unescape(re.sub(r"<[^>]*>", " ", value)).split())


def term_facts(row, position):
    year, semester = divmod(position, 2)
    prefix = f"YEAR {ORDINALS[year]}, SEMESTER {ORDINALS[semester]}"
    match = re.fullmatch(re.escape(prefix) + r" \(TOTAL UNITS: (\d+)\)", visible(row["title"]))
    require(match, "unexpected year or semester")
    total = int(match[1])
    body = visible(row["content"])
    amounts = list(map(int, re.findall(r"(?<![.\w-])(\d+)\s*units?\b", body, re.I)))
    require(amounts and min(amounts) > 0 and sum(amounts) == total and
            len(amounts) == len(re.findall(r"(?<![a-z])units?\b", body, re.I)), "term units do not balance")
    number = NUMBERS[position]
    anchor = re.compile(r'<p>\s*' + number + r'\s+<a\b[^>]*\bhref="(https://arch\.usc\.edu/courses/' +
                        number.lower() + r'-[a-z0-9-]+)"', re.I)
    links = anchor.findall(row["content"])
    require(len(links) == 1, "selected course number and URL no longer agree")
    return dict(year=year + 1, semester=semester + 1, units=total, line_count=len(amounts),
                example_number=number, course_url=links[0])


def extract(page):
    """Cross-check the heading, eight row totals, unit split and degree authority."""
    require(page["title"] == TITLE, "source title")
    items = list(page["blocks"].values())
    blocks = {b["name"]: b for b in items}
    require(len(items) == len(blocks), "ambiguous page block")
    intro = visible(blocks["who-is-program-for"]["content"]["richText"])
    require("128 units" in intro and "optional 131" in intro, "standard and optional paths")
    head, track, footer, details = (blocks[key] for key in (
        "curriculum-head", "curriculum-track", "curriculum-footer", "requirements-accordian"))
    require(head["order"] < track["order"] < footer["order"] < details["order"], "page order")
    require("2026-2027 Academic Year" in visible(head["content"]["richText"]), "edition not explicit")
    require("USC Catalogue" in visible(footer["content"]["richText"]) and
            "supersede" in visible(footer["content"]["richText"]), "degree authority")
    sample = track["content"]
    require(sample["title"] == "128-UNIT SAMPLE CURRICULUM" and len(sample["rows"]) == 8,
            "not the eight-semester plan")
    terms = [term_facts(row, i) for i, row in enumerate(sample["rows"])]
    named = {visible(r["title"]): visible(r["content"]) for r in details["content"]["rows"]}
    require(len(named) == len(details["content"]["rows"]), "duplicate requirement")
    split = named["REQUIREMENTS FOR BACHELOR OF SCIENCE IN ARCHITECTURE + INVENTIVE TECHNOLOGIES"]
    amounts = list(map(int, re.findall(r"(\d+)\s+units?\b", split, re.I)))
    require(amounts == [128, 74, 48, 6] and sum(amounts[1:]) == sum(t["units"] for t in terms) == amounts[0],
            "degree totals disagree")
    require(all(s in split for s in ("core seminars", "major electives", "General Education", "free electives"))
            and "9 units" in named["ALLOCATION OF ELECTIVE UNITS"], "degree requirements changed")
    codes = ["ARCH 104", "ARCH 108"]
    require(all(re.search(r"\b" + c + r"\b", named["CORE REQUIREMENTS"]) for c in codes),
            "missing core example")
    return dict(program_id=PID, source=URL, checked="2026-12-27", edition="2026-27", degree_units=amounts[0],
                core_and_major_electives=amounts[1], general_education=amounts[2], free_electives=amounts[3],
                school_elective_minimum=9, optional_units=131, core_examples=codes, heading_edited=head["lastEdit"][:10],
                sample_edited=track["lastEdit"][:10], requirements_edited=details["lastEdit"][:10],
                authority="USC Catalogue", terms=terms)


def verify():
    data = read_json(FACTS)
    require(digest(packed(data).encode()) == FACT_DIGEST, "frozen USC facts changed")
    return data


def compare(stream):
    page, sha = object_from_page(stream)
    facts = extract(page)
    require(facts == verify(), "the selected school facts changed")
    require(sha == PAGE_OBJECT, "the page object changed outside the selected facts")
    return sha


class SamePage(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def read_public_page(url, examine):
    require(url in {URL, "https://arch.usc.edu/bachelor-of-architecture",
                    "https://arch.usc.edu/bachelor-of-science-architectural-studies"}, "unknown program URL")
    request = Request(url, headers={"Accept-Encoding": "gzip"})
    with build_opener(SamePage).open(request, timeout=30) as response:
        require(response.status == 200 and response.geturl() == url, "unexpected page")
        mode = response.headers.get("Content-Encoding", "").lower()
        require(mode in ("", "identity", "gzip"), "unsupported content coding")
        body = gzip.GzipFile(fileobj=response) if mode == "gzip" else response
        return examine(body)


def online():
    return read_public_page(URL, compare)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--html", type=Path, help="compare one local copy of the public HTML")
    group.add_argument("--online", action="store_true", help="read the public USC program page once")
    args = parser.parse_args()
    if args.online:
        print(online())
    elif args.html:
        with args.html.open("rb") as f:
            print(compare(f))
    else:
        print(packed(verify()))


if __name__ == "__main__":
    main()
