"""Opt-in, serial reader for a fixed set of weekly, public AV Rooms views."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
from time import sleep
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, Request, build_opener
from urllib.robotparser import RobotFileParser

from .public import BASE, cache_name, digest, parse, read, require, selected, spec, url

AGENT = "University timetable research/1.0"


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise ValueError("Review changed URL before proceeding")


def _read(uri, delay):
    sleep(delay)
    with build_opener(NoRedirect()).open(Request(uri, headers={"User-Agent": AGENT}), timeout=28) as f:
        require(f.geturl() == uri and f.status == 200, "Unexpected response status")
        typ = "text/plain" if uri.endswith("/robots.txt") else "text/html"
        require(f.headers.get_content_type() == typ, "Unrecognized response type")
        raw = f.read(3000001)
        require(0 < len(raw) <= 3000000, "Unexpected source size")
        return raw


def fetch(folder, limit=None):
    design = spec()
    rules = RobotFileParser()
    robots = _read(design["sources"]["robots"], 5.5).decode("utf8")
    rules.parse(robots.splitlines())
    delay = max(5.5, float(rules.crawl_delay(AGENT) or 0) + 0.5)
    rate = rules.request_rate(AGENT)
    if rate:
        delay = max(delay, rate.seconds + 0.5)
    folder.mkdir(exist_ok=True, parents=True)
    count = 0
    unknown = []
    for week, code in selected():
        uri = url(week, code)
        target = folder / cache_name(week, code)
        require(re.fullmatch(re.escape(BASE) + r"/building/\d{3}[a-z]?/schedule/\?view=week&date=\d{4}-\d\d-\d\d", uri)
                and rules.can_fetch(AGENT, uri), "Review site access policy")
        if target.is_file():
            rec = read(target.resolve())
            require(rec["url"] == uri and rec["digest"] == digest(rec["minutes"]),
                    "Stored display changed")
            continue
        if limit is not None and count >= limit:
            break
        count += 1
        for attempt in range(2):
            try:
                raw = _read(uri, delay + attempt * 4)
                break
            except HTTPError as e:
                if 400 <= e.code < 500:
                    raise ValueError("Stop and review access") from None
                if attempt:
                    raw = None
            except OSError:
                if attempt:
                    raw = None
        if raw is None:
            unknown.append(target.name)
            print(week, code, "Connection unavailable", flush=True)
            continue
        retrieved = datetime.now(timezone.utc).isoformat(timespec="seconds")
        try:
            rows = parse(raw.decode("utf8"), week, code)
        except ValueError as ex:
            print(week, code, "Check layout", str(ex)[:70], flush=True)
            unknown.append(target.name)
            if len(unknown) == 3:
                raise ValueError("Review parser before continuing") from None
            continue
        rec = dict(url=uri, checked=retrieved, response_sha256=sha256(raw).hexdigest(),
                   digest=digest(rows), minutes=rows)
        text = json.dumps(rec, sort_keys=True, separators=(",", ":"))
        require("@" not in text, "Refusing unexpected text")
        with target.open("x", encoding="utf8", newline="\n") as f:
            f.write(text + "\n")
        print(week, code, len(rows), flush=True)
    if unknown:
        raise ValueError("Incomplete weekly summaries. Inspect before retrying.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()
    fetch(args.folder, args.limit)
