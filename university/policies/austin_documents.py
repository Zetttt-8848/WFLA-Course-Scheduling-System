"""P96. Public UT Austin 2026-fall syllabus-file audit. No body text or personal data released."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import time
import urllib.request
import urllib.robotparser

from . import austin_hb

BATCH_HASH = "bc6748e78540bab80d892d9482255baa8f7cc5a5f412d2e8d3eae6db06d2646a"
# Missing response or earlier local size limit. No negative inferences about an offering.
INCOMPLETE = frozenset(("17399111", "17376367", "17376821", "17795433", "17795363",
                        "17795252", "17795201", "17795189"))
SIZE_LIMIT = frozenset(("17759353", "17379118"))
TEXT_UNCLEAR = "17793857"
LIMIT = 36_000_000
HOST = "https://utdirect.utexas.edu"


def _id(href):
    if not austin_hb.DOC_URL.fullmatch(href):
        raise ValueError("Expected a public UT syllabus link")
    return href.rsplit("/", 2)[1]


def _select(docs):
    records = [d for d in docs if d["course"] in austin_hb.COURSES]
    direct = {d["url"] for d in records if d["kind"] == "ut_document"}
    others = {d["url"] for d in records if d["kind"] == "simple_syllabus"}
    if (len(records) != 671 or len({d["unique"] for d in records}) != 671
            or len(direct) != 295 or len(others) != 38 or any(d["term"] != "2026-fall" for d in records)
            or not ((INCOMPLETE | SIZE_LIMIT | {TEXT_UNCLEAR}) <= {_id(url) for url in direct})):
        raise ValueError("Use the original eight P87 subject groups")
    return records, direct


def status(docs):
    """Reference status by indexed number. Receipt is not a verified time, seat, or eligibility."""
    records, _ = _select(docs)
    for d in records:
        state = "external_unverified"
        if d["kind"] == "ut_document":
            number = _id(d["url"])
            state = ("transport_incomplete" if number in INCOMPLETE else "size_limit" if number in SIZE_LIMIT
                     else "text_unclear" if number == TEXT_UNCLEAR else "file_received")
        yield dict(course=d["course"], unique=d["unique"], status=state,
                   pdf_checked=state in ("file_received", "text_unclear"),
                   schedule_verified=None, active=None, capacity=None)


def _digest(pairs):
    return sha256("".join(h+" "+pairs[h]+"\n" for h in sorted(pairs)).encode()).hexdigest()


def audit(docs, receipts):
    """Compare by original result intersection. Do not force new successes to become failures."""
    records, urls = _select(docs)
    original = {h for h in urls if _id(h) not in INCOMPLETE | SIZE_LIMIT}
    supplied = {}
    with Path(receipts).open(encoding="utf8") as f:
        for line in f:
            r = json.loads(line)
            url, digest = r["url"], r["sha"]
            if url not in urls:
                continue  # Untargeted courses, such as the three P88 review documents.
            if url in supplied or not re.fullmatch("[0-9a-f]{64}", digest):
                raise ValueError("Duplicate or malformed document receipt")
            supplied[url] = digest
    common = {url: supplied[url] for url in original & supplied.keys()}
    return dict(replayed_urls=len(supplied), original_intersection=len(common),
                missing_original_urls=len(original)-len(common),
                additional_successes=len(supplied)-len(common),
                baseline_match=len(common) == 285 and _digest(common) == BATCH_HASH,
                distinct_files=len(set(supplied.values())),
                covered_numbers=sum(d["url"] in supplied for d in records),
                original_status_by_number=dict(Counter(d["status"] for d in status(records))))


def _receipt(stream):
    """Read in small chunks. Never write a PDF; reject size/truncation and non-PDF responses."""
    digest = sha256()
    size = 0
    suffix = b""
    while chunk := stream.read(65536):
        if size == 0 and not chunk.startswith(b"%PDF-"):
            raise ValueError("Response is not a public PDF; acquisition stopped")
        size += len(chunk)
        if size > LIMIT:
            raise ValueError("Local PDF size limit exceeded")
        digest.update(chunk)
        suffix = chunk[-4096:] if len(chunk) >= 4096 else (suffix+chunk)[-4096:]
    if b"%%EOF" not in suffix:
        raise ValueError("Incomplete PDF")
    return digest.hexdigest()


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError("Redirected request; stop and review")


def collect(index, output, *, local_directory=None, public=False):
    """Explicit opt-in. A new receipt list is never merged into the frozen reference.

    Online requests use only the P87 hash-verified syllabus column. Stop the batch
    on access denial, redirects or non-PDF responses. No credentials, workarounds,
    hidden endpoints, concurrency or retries.
    """
    if (local_directory is not None) == public:
        raise ValueError("Select one source type")
    _, urls = _select(austin_hb.sections(index))
    target = Path(output)
    if target.exists():
        raise FileExistsError("Provide a new local receipt file")
    if public:
        client = urllib.request.build_opener(_NoRedirect)
        robots = urllib.robotparser.RobotFileParser()
        with client.open(HOST+"/robots.txt", timeout=35) as r:
            if r.status != 200:
                raise ValueError("Check access rules")
            robots.parse(r.read(1_000_000).decode("utf8").splitlines())
        if any(not robots.can_fetch("*", url) for url in urls):
            raise ValueError("Robots directives do not allow this set")
        delay = max(4.2, robots.crawl_delay("*") or 0)
        rate = robots.request_rate("*")
        if rate:
            delay = max(delay, rate.seconds / max(1, rate.requests))
    count = 0
    with target.open("x", encoding="utf8", newline="\n") as f:
        for url in sorted(urls):
            if public:
                time.sleep(delay)
                context = client.open(url, timeout=35)
            else:
                file = Path(local_directory)/(_id(url)+".pdf")
                if not file.is_file():
                    continue
                context = file.open("rb")
            with context as stream:
                if public and (stream.status != 200 or stream.url != url):
                    raise ValueError("Check the public link before further requests")
                digest = _receipt(stream)
            f.write(json.dumps(dict(url=url, sha=digest, at=datetime.now(timezone.utc).isoformat()))+"\n")
            f.flush()
            count += 1
    return count


def summary():
    return dict(indexed_numbers=671, direct_urls=295, external_urls_unverified=38, successful_urls=285,
                distinct_pdfs=139, pages_before_deduplication=4684, distinct_document_pages=1330,
                successfully_linked_numbers=580, text_extraction_flagged=8, missing_by_transport=15,
                missing_by_size=2, external_numbers=74, confirmed_attendance=None)


def progress_rows():
    yield dict(school_id="utexas.edu", term="2026-fall", scenario_id="ut_syllabus_file_audit",
               run_id="austin-receipts-p96-20261226", evidence_type="real_partial",
               artifact_path="university/policies/AUSTIN_DOCUMENTS.md", status="reference_only",
               blocker="access_and_document_gaps_coverage_not_verified_regular_meetings", coverage=summary())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--index", type=Path)
    parser.add_argument("--receipts", type=Path)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--directory", type=Path)
    source.add_argument("--public", action="store_true")
    args = parser.parse_args()
    if args.receipts is None and args.index is None and not args.public and args.directory is None:
        print(json.dumps(summary(), indent=2))
        return
    if args.index is None or args.receipts is None:
        parser.error("Supply both --index and --receipts")
    if args.public or args.directory is not None:
        collect(args.index, args.receipts, local_directory=args.directory, public=args.public)
    print(json.dumps(audit(austin_hb.sections(args.index), args.receipts), indent=2))


if __name__ == "__main__":
    main()
