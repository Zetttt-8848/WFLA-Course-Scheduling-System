"""Compare against the original 285 receipts and the eleven checked PDFs. No network access."""

from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path

from ....policies import austin_hb as hb
from . import INPUT, ORIGINAL, SOURCES, coverage, p90, p96, require, stage


def build(root, old):
    import pymupdf
    projection = Path(os.environ["WFLA_AUSTIN_HB"])
    require(sha256(projection.read_bytes()).hexdigest() == INPUT["P87"], "Use original HB projection")
    sections = hb.sections(projection)
    baseline = p96.audit(sections, old)
    require(baseline["baseline_match"] and baseline["replayed_urls"] == 285, "Use original P96 receipts")
    rows, urls = p96._select(sections)
    snapshot = [json.loads(line) for line in Path(old).read_text("utf8").splitlines()]
    prior = {r["url"]: r["sha"] for r in snapshot if r["url"] in urls}
    count = {r["url"]: r["count"] for r in snapshot if r["url"] in urls}
    require(len(prior) == 285 and p96._digest(prior) == ORIGINAL, "Receipt set changed")
    require({r["unique"] for r in rows if r["course"] == "CH 104M" and r["kind"] == "ut_document"
             and p96._id(r["url"]) in SOURCES} == p90.UNREAD, "Earlier chemistry gaps differ")
    all_files = prior.copy()
    records = {}
    for key in sorted(SOURCES):
        url, = [link for link in urls if p96._id(link) == key]
        registrations = [r for r in rows if r["url"] == url]
        course, = {r["course"] for r in registrations}
        subdir = "selected" if key in ("17399111", "17759353") else "p96"
        file = Path(root) / subdir / (key+".pdf")
        with file.open("rb") as source:
            sha = p96._receipt(source)
        require((url in prior) == (key == p96.TEXT_UNCLEAR) and prior.get(url, sha) == sha,
                "Receipt state or text-flagged bytes changed")
        with pymupdf.open(file) as pdf:
            require(not pdf.needs_pass and not pdf.is_repaired, "Do not trust partial PDFs")
            count[url] = len(pdf)
        all_files[url] = sha
        records[key] = dict(course=course, numbers=len(registrations), previous=stage(key),
                           bytes=file.stat().st_size, pages=count[url], sha256=sha, baseline_content=sha in prior.values())
    info = dict(term="2026-fall", checked_utc=["2026-12-29", "2026-12-30"],
                earlier_sha256=ORIGINAL, combined_sha256=p96._digest(all_files),
                projection=INPUT["P87"], receipts=records, pass_95=None)
    stats = coverage(info)
    unique = {v: count[u] for u, v in all_files.items()}
    expected = (len(all_files), len(unique), sum(count.values()), sum(unique.values()),
                sum(r["url"] in all_files for r in rows))
    require(expected == tuple(stats[k] for k in ("combined_direct_urls", "different_pdfs",
        "pdf_pages_with_repeats", "different_pdf_pages", "combined_direct_numbers")),
        "Raw totals disagree with the portable bridge")
    return info
