"""Low-rate, resumable collection of the named public undergraduate program pages."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import time
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from urllib.robotparser import RobotFileParser

from ..model import BASE, PRIMARY, digest, read_rows


TARGETS = {
    "illinois.edu": "catalog.illinois.edu",
    "nyu.edu": "bulletins.nyu.edu",
    "wisc.edu": "guide.wisc.edu",
    "upenn.edu": "catalog.upenn.edu",
    "ufl.edu": "catalog.ufl.edu",
    "unc.edu": "catalog.unc.edu",
    "uci.edu": "catalogue.uci.edu",
}
SAMPLES = {
    "illinois.edu": "https://catalog.illinois.edu/undergraduate/engineering/computer-science-bs/",
    "upenn.edu": "https://catalog.upenn.edu/undergraduate/programs/computer-science-bas/",
}
CACHE = Path("tmp/catalogs/plan-cache")
AGENT = "UniversityCoursePlanning"


def candidates(school):
    return [p for p in read_rows(BASE / "programs" / (school + ".jsonl")) if p["kind"] in PRIMARY]


def read(url, host):
    req = Request(url, headers={"User-Agent": AGENT + "/1.0 (undergraduate catalog research)"})
    with urlopen(req, timeout=25) as response:
        if response.status != 200:
            raise HTTPError(url, response.status, "not a completed download", response.headers, None)
        dest = urlsplit(response.geturl())
        if dest.hostname != host or dest.scheme != "https":
            raise ValueError("off-catalog redirect")
        body = response.read(3_000_001)
    if len(body) > 3_000_000:
        raise ValueError("oversize response")
    return body


def collect(school, cache):
    host = TARGETS[school]
    urls = sorted({p["url"] for p in candidates(school)})
    if school in SAMPLES:
        urls = [url for url in urls if url == SAMPLES[school]]
    directory = cache / school
    directory.mkdir(parents=True, exist_ok=True)
    missing = [url for url in urls if not (directory / (digest(url.encode()) + ".html")).exists()]
    if not missing:
        return
    failure = []
    robot = RobotFileParser()
    try:
        robot.parse(read("https://" + host + "/robots.txt", host).decode().splitlines())
    except HTTPError as exc:
        if exc.code != 404:
            print(school, "collection paused while checking public access", exc.code, flush=True)
            return
        robot.parse([])
    except (OSError, ValueError) as exc:
        print(school, "cannot verify public access", type(exc).__name__, flush=True)
        return
    pause = max(1.8, robot.crawl_delay(AGENT) or 0)
    for i, url in enumerate(missing, 1):
        parsed = urlsplit(url)
        if (parsed.hostname != host or parsed.scheme != "https" or parsed.query or parsed.username
                or not robot.can_fetch(AGENT, url)):
            failure.append((url, "unavailable"))
            continue
        time.sleep(pause)
        try:
            content = read(url, host)
            if b"<html" not in content.lower() or b"Access Denied" in content:
                raise ValueError("not a public catalog page")
            path = directory / (digest(url.encode()) + ".html")
            temp = path.with_suffix(".part")
            temp.write_bytes(content)
            temp.replace(path)
        except (OSError, ValueError) as exc:
            failure.append((url, type(exc).__name__))
            if isinstance(exc, HTTPError) and exc.code in {202, 401, 403, 429, 503}:
                print(school, "collection paused", exc.code, flush=True)
                break
        if i % 40 == 0:
            print(school, i, "of", len(missing), "failed", len(failure), flush=True)
    print(school, "cached", len(list(directory.glob("*.html"))), "of", len(urls),
          "failures", len(failure), flush=True)


def main():
    opt = argparse.ArgumentParser(description=__doc__)
    opt.add_argument("--cache", type=Path, default=CACHE)
    opt.add_argument("--school", choices=TARGETS, action="append")
    opt.add_argument("--parallel", type=int, choices=range(1, len(TARGETS) + 1), default=3,
                     help="maximum number of distinct catalog hosts, one request at a time per host")
    args = opt.parse_args()
    if args.cache.resolve().is_relative_to(BASE):
        opt.error("keep raw pages outside the released directory")
    with ThreadPoolExecutor(max_workers=args.parallel) as pool:
        jobs = [pool.submit(collect, school, args.cache) for school in sorted(set(args.school or TARGETS))]
        for job in jobs:
            job.result()


if __name__ == "__main__":
    main()
