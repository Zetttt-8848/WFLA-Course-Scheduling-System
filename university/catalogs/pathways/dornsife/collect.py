"""Optional, rate-limited collection of the public advising site's sample degree charts."""

from __future__ import annotations

import time
from urllib.error import HTTPError
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser

from ...model import BASE, clean, digest
from ...verify import require
from ..fetch import CACHE, AGENT, fetch, load, read

HOST = "dornsife.usc.edu"
INDEX = "https://dornsife.usc.edu/advising/sample-course-plans/"


def chart_path(cache, url):
    return cache / HOST / (digest(url.encode()) + ".pdf")


def listing(cache):
    from lxml import html
    b = html.fromstring(load(cache, INDEX).decode("utf8"))
    links = []
    for a in b.xpath("//a[@href]"):
        url = urljoin(INDEX, a.get("href"))
        if not url.lower().endswith(".pdf"):
            continue
        parts = urlsplit(url)
        require(parts.netloc == HOST and parts.scheme == "https" and not parts.query and
                not parts.fragment and parts.path.startswith("/advising/wp-content/uploads/"), "new PDF host")
        links.append((clean(" ".join(a.itertext())), url))
    require(len(links) == len(set(u for s, u in links)) == 133 and "Worksheet" in links[0][0]
            and "Guide" in links[1][0], "new index edition")
    return dict(enumerate(links[2:], 2))


def collect(cache=CACHE):
    require(not cache.resolve().is_relative_to(BASE.resolve()), "keep raw cache out of repository data")
    fetch([INDEX], cache)
    links = listing(cache)
    missing = [i for i, (_, u) in links.items() if not chart_path(cache, u).exists()]
    if not missing:
        return
    robot = RobotFileParser()
    try:
        robot.parse(read("https://" + HOST + "/robots.txt", HOST).decode("utf-8").splitlines())
    except HTTPError as exc:
        if exc.code != 404:
            raise
        robot.parse([])
    delay = max(2, robot.crawl_delay(AGENT) or 0)
    for i in missing:
        _, u = links[i]
        if not robot.can_fetch(AGENT, u):
            print("not accessible", i, flush=True)
            continue
        time.sleep(delay)
        path = chart_path(cache, u)
        try:
            raw = read(u, HOST)
            require(raw.startswith(b"%PDF-"), "not a PDF")
            tmp = path.with_suffix(".part")
            tmp.write_bytes(raw)
            tmp.replace(path)
        except (OSError, ValueError) as e:
            print("paused" if isinstance(e, HTTPError) and e.code != 404 else "missing",
                  i, type(e).__name__, getattr(e, "code", None), flush=True)
            if isinstance(e, HTTPError) and e.code != 404:
                break
        if i % 20 == 0:
            print("checked through", i, flush=True)
    print("charts available", sum(chart_path(cache, u).exists() for _, u in links.values()), flush=True)


if __name__ == "__main__":
    collect()
