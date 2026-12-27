"""Optional, rate-limited public course-list check. Never follow detail links."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
from time import sleep
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, Request, build_opener
from urllib.robotparser import RobotFileParser

from .public import BASE, courses, digest, parse, read, require, spec, url

AGENT = "University timetable research/1.0"


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise ValueError("Review changed public URL before continuing")


def get(uri, delay):
    sleep(delay)
    request = Request(uri, headers={"User-Agent": AGENT})
    with build_opener(NoRedirect()).open(request, timeout=25) as f:
        expected = "text/plain" if uri.endswith("/robots.txt") else "text/html"
        require(f.status == 200 and f.geturl() == uri and f.headers.get_content_type() == expected,
                "Review the public response")
        raw = f.read(2000001)
        require(0 < len(raw) <= 2000000, "Unexpected list size")
        return raw


def rules():
    try:
        raw = get(BASE + "/robots.txt", 6)
    except HTTPError as exc:
        if exc.code == 404:
            return None, 6
        raise
    parser = RobotFileParser()
    parser.parse(raw.decode("utf-8").splitlines())
    delay = max(6, (parser.crawl_delay(AGENT) or 0) + 1)
    rate = parser.request_rate(AGENT)
    return parser, max(delay, rate.seconds + 1) if rate else delay


def fetch(folder, limit=None, extended=False):
    spec()
    folder = folder.resolve()
    folder.mkdir(exist_ok=True, parents=True)
    ruleset, delay = rules()
    errors = []
    count = 0
    missing = 0
    for code in courses():
        uri = url(code)
        require(ruleset is None or ruleset.can_fetch(AGENT, uri), "Recheck site policy")
        path = folder / f"{code}.json"
        if path.exists():
            rec = read(path)
            require(rec["url"] == uri and rec["digest"] == digest(rec["rows"]), "Check saved course")
            require(all(("note_labels" in row) == extended for row in rec["rows"].values()),
                    "Use a separate directory for a different field set")
            continue
        if limit is not None and count >= limit:
            break
        count += 1
        try:
            raw = get(uri, delay)
        except HTTPError as exc:
            if exc.code != 404:
                raise ValueError(f"Stop and review HTTP {exc.code}") from None
            raw = None
        except OSError:
            errors.append(code)
            print(code, "connection problem", flush=True)
            if len(errors) >= 3:
                raise ValueError("Review connectivity before continuing") from None
            continue
        checked = datetime.now(timezone.utc).isoformat(timespec="seconds")
        status, checksum = (200, sha256(raw).hexdigest()) if raw else (404, None)
        missing = missing + 1 if raw is None else 0
        try:
            rows = parse(raw.decode("latin1"), code, extended=extended) if raw else {}
        except (ValueError, IndexError):
            print(code, "review public page layout", flush=True)
            errors.append(code)
            if len(errors) >= 3:
                raise ValueError("Review layout before continuing") from None
            continue
        rec = dict(url=uri, checked=checked, http_status=status, response_sha256=checksum,
                   digest=digest(rows), rows=rows)
        text = json.dumps(rec, sort_keys=True, separators=(",", ":"))
        require("@" not in text, "Unexpected text in normalized record")
        with path.open("x", encoding="utf8", newline="\n") as f:
            f.write(text + "\n")
        print(code, status, len(rows), flush=True)
        if missing == 5:
            raise ValueError("Five consecutive missing pages. Verify the legacy link pattern.")
    require(not errors, "Review missing pages before replay")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("--limit", type=int)
    p.add_argument("--extended", action="store_true", help="Include note flags, credits and common exams")
    args = p.parse_args()
    fetch(args.folder, args.limit, args.extended)
