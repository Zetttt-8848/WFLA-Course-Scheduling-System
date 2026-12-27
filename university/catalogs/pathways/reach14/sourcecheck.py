"""Match optional local copies to recorded bytes. No crawling, uploads, or source redistribution."""
from __future__ import annotations

import argparse
import gzip
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.parse import urldefrag, urlsplit

from ...model import digest, packed
from ...verify import require
from . import decisions

MAX_BYTES = 3_000_000


def inventory(rows=None):
    """Count every page observation, but only retain one physical document per digest."""
    documents = {}
    for item in (decisions.index() if rows is None else rows).values():
        for ref in item["observations"]:
            if ref["via"] != "page":
                continue
            sha = ref["sha256"]
            url = urldefrag(ref["url"]).url
            doc = documents.setdefault(sha, {"sha256": sha, "url": url, "observations": 0, "eligible": 0})
            require(doc["url"] == url, "different page paths share a digest")
            doc["observations"] += 1
            doc["eligible"] += bool(ref["metrics"])
    require(len({d["url"] for d in documents.values()}) == len(documents), "document changed during capture")
    return documents


class Page(HTMLParser):
    """Read public text and the two explicitly documented USC curriculum sections."""

    def __init__(self):
        super().__init__()
        self.tag = None
        self.words = []
        self.course_data = []

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style"}:
            self.tag = "data" if tag == "script" and dict(attrs).get("type") == "application/json" else tag

    def handle_endtag(self, tag):
        if tag in {"script", "style"}:
            self.tag = None

    def handle_data(self, data):
        if self.tag == "data":
            self.course_data.append(data)
        elif self.tag is None:
            self.words.append(data)


def includes(text, *terms):
    clean = lambda s: re.sub(r"[^a-z0-9]", "", s.casefold())
    plain = clean(text)
    require(all(clean(x) in plain for x in terms), "document locator or factual marker missing")


def html_markers(url, data):
    page = Page()
    page.feed(data.decode("utf-8", errors="replace"))
    page.close()
    content = " ".join(page.words)
    host = urlsplit(url).hostname
    if host == "iovine-young.usc.edu":
        pages = [json.loads(s).get("props", {}).get("pageProps", {}).get("page", {}).get("data", {})
                 for s in page.course_data if s.strip().startswith("{")]
        body, = [p["body"] for p in pages if isinstance(p, dict) and isinstance(p.get("body"), list)]
        if url.endswith("/bs-in-human-technology-interaction"):
            includes(body[9]["primary"]["text"][0]["text"], "Academy Technology Requirements", "12 Units")
            options = body[10]["items"][0]["accordion_content"]
            for item, code in zip(options[:2], ("ACAD 217", "ACAD 288"), strict=True):
                includes(item["text"], code, "Units 4")
        else:
            includes(body[1]["primary"]["text"][0]["text"], "128 units", "52 units", "36 units", "40 units")
    elif host == "bulletin.georgetown.edu":
        includes(content, "International Business Regional Studies", "International Political Economy and Business",
                 "each major requires 18 credits", "language requirement", "STRT 3260", "STRT 4270")
    elif host == "catalog.gatech.edu":
        includes(content, "Computer Engineering", "KAIST", "Dual BS")
    elif url.endswith("/undergraduate-program-finder"):
        includes(content, "Additional Major in Environmental Policy", "humanities and the arts",
                 "natural science and technology", "Applied Multilingual Studies", "Social and Political History")
    elif url.endswith("/projects-tackle-challenges.html"):
        includes(content, "Fall 2018", "Global Studies Capstone", "independent projects")
    elif url.endswith("/history-ba/"):
        includes(content, "History BA")
    elif url.endswith("/steinbrenner/undergraduate-program/index.html"):
        includes(content, "Environmental and Sustainability Studies")
    else:
        raise ValueError("unreviewed HTML document")


def pdf_markers(url, data):
    import fitz

    with fitz.open(stream=data, filetype="pdf") as pdf:
        if url.endswith("/EP20100_FINAL.pdf"):
            includes(pdf[3].get_text(), "Engineering Physics BS", "Fall 2020")
            includes(pdf[8].get_text(), "PHYS 211", "PHYS 212", "PHYS 213", "PHYS 214")
        elif url.endswith("/courses/courses.pdf"):
            includes(pdf[21].get_text(), "79-400 Advanced Seminar in Anthropology")
            includes(pdf[23].get_text(), "79-506 Undergraduate Internship Anthropology")
        elif url.endswith("dietrich_factsheet_05_mech-access.pdf"):
            includes(pdf[0].get_text(), "Global Studies BA", "Applied Multilingual Studies BA",
                     "Social and Political History BA or BS")
        else:
            raise ValueError("unreviewed PDF document")


def check(path, *, inspect_pdf=False, documents=None):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rb") as stream:
        data = stream.read(MAX_BYTES + 1)
    require(len(data) <= MAX_BYTES, "file too large for a recorded page")
    doc = (inventory() if documents is None else documents).get(digest(data))
    require(doc is not None, "bytes differ from every reviewed source")
    if data.startswith(b"%PDF"):
        if inspect_pdf:
            pdf_markers(doc["url"], data)
        return {**doc, "markers_checked": inspect_pdf}
    html_markers(doc["url"], data)
    return {**doc, "markers_checked": True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--file", type=Path, action="append", help="a local HTML, PDF or gzip copy")
    parser.add_argument("--inspect-pdf", action="store_true", help="also check page markers using PyMuPDF")
    args = parser.parse_args()
    docs = inventory()
    if not args.file:
        for row in sorted(docs.values(), key=lambda r: r["url"]):
            print(packed(row))
    else:
        for source in args.file:
            print(packed(check(source, inspect_pdf=args.inspect_pdf, documents=docs)))


if __name__ == "__main__":
    main()
