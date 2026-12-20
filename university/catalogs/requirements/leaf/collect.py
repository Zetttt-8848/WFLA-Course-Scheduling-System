"""Collect public structural evidence only. Use a repository-external or ignored raw cache."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re
import time
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser
from urllib.error import HTTPError

from ...model import BASE, digest
from ...plans.collect import CACHE, AGENT, SAMPLES, TARGETS, candidates, read

ADDITIONAL = {
    "brown.edu": "bulletin.brown.edu",
    "columbia.edu": "bulletin.columbia.edu",
    "northwestern.edu": "catalogs.northwestern.edu",
    "jhu.edu": "e-catalogue.jhu.edu",
    "rice.edu": "ga.rice.edu",
    "ucdavis.edu": "catalog.ucdavis.edu",
    "nd.edu": "catalog.nd.edu",
    "wfu.edu": "bulletin.wfu.edu",
    "wustl.edu": "bulletin.wustl.edu",
    "yale.edu": "catalog.yale.edu"
}
INDEX = {
    "wisc.edu": "https://guide.wisc.edu/courses/",
    "unc.edu": "https://catalog.unc.edu/courses/",
    "uci.edu": "https://catalogue.uci.edu/allcourses/",
    "ufl.edu": "https://catalog.ufl.edu/UGRD/courses/"
}
ALL = {**TARGETS, **ADDITIONAL}
ROOT = Path("tmp/catalogs")


def path(root, school, course=False):
    kind = "course-cache" if course else "req-cache" if school in ADDITIONAL else CACHE.name
    return root / kind / school


def location(folder, url):
    return folder / (digest(url.encode()) + ".html")


def listing(school, raw):
    from lxml import html
    url = INDEX[school]
    prefix = urlsplit(url).path
    doc = html.fromstring(raw.decode("utf-8"))
    links = doc.xpath('//div[contains(@id,"textcontainer")]//a/@href')
    urls = {urljoin(url, k) for k in links if re.fullmatch(re.escape(prefix) + r"[A-Za-z0-9_-]+/", k)
            and not k.endswith("/course-numbering/")}
    if not urls:
        raise ValueError(f"empty subject list {school}")
    return sorted(urls)


def collect(root, school, course):
    folder = path(root, school, course)
    if folder.resolve().is_relative_to(BASE):
        raise ValueError("raw pages may not be published")
    folder.mkdir(parents=True, exist_ok=True)
    host = ALL[school]
    robot = RobotFileParser()
    try:
        robot.parse(read("https://" + host + "/robots.txt", host).decode().splitlines())
    except HTTPError as exc:
        if exc.code != 404:
            print(school, "robots check paused", exc.code, flush=True)
            return
        robot.parse([])
    except (OSError, ValueError) as exc:
        print(school, "public access check unavailable", type(exc).__name__, flush=True)
        return
    delay = max(1.8, robot.crawl_delay(AGENT) or 0)

    def download(url):
        f = location(folder, url)
        if f.is_file():
            return
        u = urlsplit(url)
        if u.scheme != "https" or u.hostname != host or u.query or u.username or not robot.can_fetch(AGENT, url):
            raise ValueError("off-site or access restricted")
        time.sleep(delay)
        raw = read(url, host)
        if b"<html" not in raw.lower() or b"Access Denied" in raw:
            raise ValueError("missing HTML")
        tmp = f.with_suffix(".part")
        tmp.write_bytes(raw)
        tmp.replace(f)
    if course:
        try:
            download(INDEX[school])
            links = listing(school, location(folder, INDEX[school]).read_bytes())
        except (OSError, ValueError) as exc:
            print(school, "index unavailable", type(exc).__name__, flush=True)
            return
    else:
        links = sorted({p["url"] for p in candidates(school)
                        if school not in SAMPLES or p["url"] == SAMPLES[school]})
    for i, url in enumerate(links, 1):
        try:
            download(url)
        except (OSError, ValueError) as exc:
            print(school, i, type(exc).__name__, getattr(exc, "code", None), flush=True)
            if isinstance(exc, HTTPError) and exc.code in {202, 401, 403, 429, 503}:
                break
        if i % 40 == 0:
            print(school, i, "/", len(links), flush=True)
    print(school, sum(location(folder, u).is_file() for u in links), "/", len(links), "available", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=ROOT)
    parser.add_argument("--course", action="store_true")
    parser.add_argument("--school", action="append")
    parser.add_argument("--parallel", type=int, choices=range(1, 5), default=3)
    args = parser.parse_args()
    allowed = INDEX if args.course else ALL
    selected = sorted(set(args.school or allowed))
    if not set(selected) <= allowed.keys():
        parser.error("unknown catalog")
    with ThreadPoolExecutor(max_workers=args.parallel) as pool:
        tasks = [pool.submit(collect, args.cache, s, args.course) for s in selected]
        for task in tasks:
            task.result()


if __name__ == "__main__":
    main()
