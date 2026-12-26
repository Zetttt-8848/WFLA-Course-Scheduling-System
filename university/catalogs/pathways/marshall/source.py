"""Follow the two undergraduate cohort lists on Marshall Academic Programs and one separately archived sample."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from pathlib import Path
from time import sleep
from urllib.parse import urljoin
from urllib.request import urlopen

from ...model import digest, read_json, write_json, write_rows
from ...verify import require
from ..westwood.proof import retry

SCHOOL = "usc.edu"
REVIEW = "2026-12-26"
VERSION = "usc-marshall-plans-v1"
TERM = "multiple_cohorts"
HOST = "https://students.marshall.usc.edu"
BASE = HOST + "/current-students/academic-advising/academic-programs"
FILES = HOST + "/sites/default/files/"
ARCHIVE = FILES + "2017-02/BAIR_4YR_2016.pdf"
WORLD = HOST + "/media/58950"
PROGRAMS = ("BUAD", "BUAD", "BUAD", "ACCT", "BCA", "BUAI", "REFD", "BUAD", "BUAD", "BUAD",
            "ACCT", "BAIR", "BCA", "BUAI", "REFD", "ACFN", "WBB")
TITLES = {
    "BUAD": "Business Administration (BS)", "ACCT": "Accounting (BS)", "BCA": "Business of Cinematic Arts (BS)",
    "BUAI": "Artificial Intelligence for Business (BS)", "REFD": "Real Estate Finance and Development (BS)",
    "BAIR": "Business Administration (International Relations) (BS)",
    "ACFN": "Accounting and Finance (BS)", "WBB": "Business Administration (World Program) (BS)",
}
CURRENT = "fall_2026_or_later"
PRIOR = "fall_2021_through_spring_2026"


def text(node):
    return " ".join(node.text_content().split())


def menu(raw, wbb):
    from lxml import html
    page = html.fromstring(raw)
    first, last = "Fall 2026 or later", "Fall 2021- Spring 2026"
    require(first in text(page) and last in text(page), "cohort labels changed")
    headings = [(j, text(e), urljoin(BASE, e.get("href"))) for j, e in enumerate(page.xpath("//a[@href]"), 1)
                if text(e).startswith("B.S.")]
    require(len(headings) == len(PROGRAMS), "review index")
    index = []
    for n, ((at, label, url), tag) in enumerate(zip(headings, PROGRAMS, strict=True), 1):
        expected = {"ACCT": "Accounting", "BUAD": "Business Administration"}.get(tag, f"({tag})")
        require(expected in label and at == 58+n, "plan order changed")
        if n == 12:
            require(url.startswith("https://catalogue.usc.edu/"), "unexpected BAIR link")
        elif n == 17:
            require(url == WORLD, "unexpected WBB link")
        else:
            require(url.startswith(FILES) and url.endswith(".pdf"), "review document host")
        index.append({"ref": n, "at": at, "cohort": CURRENT if n <= 7 else PRIOR, "tag": tag, "url": url,
                      "type": "catalog_link_only" if n == 12 else "media_landing" if n == 17 else "pdf"})
    media = html.fromstring(wbb)
    slide, = [urljoin(WORLD, n.get("href")) for n in media.xpath("//a[@href]") if ".pptx" in n.get("href")]
    require(slide.startswith(FILES) and slide.endswith(".pptx"), "unrecognized WBB slides")
    index[-1]["download"] = slide
    index.append({"ref": 18, "at": None, "cohort": "archive_year_unconfirmed", "tag": "BAIR", "url": ARCHIVE,
                  "type": "supplemental_archive_pdf"})
    return index


def _get(url):
    require(url in (BASE, WORLD) or (url.startswith(FILES) and url.endswith((".pdf", ".pptx"))), "unlisted target")
    with urlopen(url, timeout=45) as res:
        require(res.url == url, "redirect")
        data = res.read(8_000_001)
    require(len(data) <= 8_000_000, "unexpectedly large")
    return data


def _read(path, url):
    if path is not None:
        return path.read_bytes()
    sleep(1.75)
    return retry(_get, url)


def project(folder, local=None):
    from . import grid
    root = _read(local / "academic.html" if local else None, BASE)
    wbb = _read(local / "wbb.html" if local else None, WORLD)
    menu_rows = menu(root, wbb)
    date = REVIEW if local else datetime.now(timezone.utc).date().isoformat()
    paths = []
    for row in menu_rows:
        if row["type"] == "catalog_link_only":
            continue
        ref, url = row["ref"], row.get("download", row["url"])
        suffix = ".pptx" if ref == 17 else ".pdf"
        data = _read(local / f"p{ref}{suffix}" if local else None, url)
        if local:
            info = read_json(local / f"p{ref}.json")
            require(info["sha256"] == digest(data) and info["url"] == url == info["final"], "cache mismatch")
            day = info["retrieved"][:10]
        else:
            day = datetime.now(timezone.utc).date().isoformat()
        row.update({"sha256": digest(data), "reviewed": day})
        paths.extend(grid.extract(row, data))
    folder.mkdir(parents=True, exist_ok=False)
    write_json(folder / "sources.json", {"index": BASE, "index_sha256": digest(root), "reviewed": date,
               "world": WORLD, "world_sha256": digest(wbb), "items": menu_rows})
    write_rows(folder / "paths.jsonl", paths)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument("--from-local", type=Path)
    mode.add_argument("--fetch", action="store_true")
    cli.add_argument("--out", type=Path, required=True)
    args = cli.parse_args()
    require(not args.out.exists(), "choose a fresh directory")
    project(args.out, args.from_local)
