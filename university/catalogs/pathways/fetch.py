"""One low-rate worker per public web host. Keep raw pages only in a compressed local cache."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import gzip
from pathlib import Path
import time
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from urllib.robotparser import RobotFileParser

from ..model import BASE, digest
from ..plans.collect import AGENT, read as default_read

CACHE = Path("tmp/catalogs/pathways")


def read(url, host):
    if host != "coursecatalog.web.cmu.edu":
        return default_read(url, host)
    # The CMU chain needs a current CA list on some Windows installations.
    import certifi
    import ssl
    req = Request(url, headers={"User-Agent": AGENT + "/1.0 (undergraduate catalog research)"})
    with urlopen(req, timeout=25, context=ssl.create_default_context(cafile=certifi.where())) as response:
        if response.status != 200:
            raise HTTPError(url, response.status, "incomplete response", response.headers, None)
        dest = urlsplit(response.geturl())
        if dest.hostname != host or dest.scheme != "https":
            raise ValueError("off-catalog redirect")
        raw = response.read(3_000_001)
    if len(raw) > 3_000_000:
        raise ValueError("oversize page")
    return raw


def file(root, url):
    return root / urlsplit(url).hostname / (digest(url.encode()) + ".html.gz")


def load(root, url):
    return gzip.decompress(file(root, url).read_bytes())


def retrieve(host, links, root):
    if root.resolve().is_relative_to(BASE):
        raise ValueError("raw cache must be outside release")
    urls = [u for u in dict.fromkeys(links) if not file(root, u).is_file()]
    if not urls:
        return
    robot = RobotFileParser()
    try:
        robot.parse(read("https://" + host + "/robots.txt", host).decode("utf8").splitlines())
    except HTTPError as exc:
        if exc.code != 404:
            print(host, "public-access check paused", exc.code, flush=True)
            return
        robot.parse([])
    except (OSError, ValueError) as exc:
        print(host, "public-access check failed", type(exc).__name__, flush=True)
        return
    pause = max(2, robot.crawl_delay(AGENT) or 0)
    for i, url in enumerate(urls, 1):
        parts = urlsplit(url)
        if parts.hostname != host or parts.scheme != "https" or parts.username or parts.query or parts.fragment:
            raise ValueError("unexpected host or URL")
        if not robot.can_fetch(AGENT, url):
            print(host, i, "not accessible", flush=True)
            continue
        time.sleep(pause)
        try:
            raw = read(url, host)
            if b"<html" not in raw.lower() or b"Access Denied" in raw:
                raise ValueError("unexpected document")
            target = file(root, url)
            target.parent.mkdir(parents=True, exist_ok=True)
            chunk = target.with_suffix(".part")
            chunk.write_bytes(gzip.compress(raw, compresslevel=5, mtime=0))
            chunk.replace(target)
        except (OSError, ValueError) as exc:
            print(host, i, type(exc).__name__, getattr(exc, "code", None), flush=True)
            if isinstance(exc, HTTPError) and exc.code in {202, 401, 403, 429, 503}:
                break
        if i % 40 == 0:
            print(host, i, "/", len(urls), flush=True)
    print(host, sum(file(root, u).exists() for u in urls), "/", len(urls), "added", flush=True)


def fetch(urls, root=CACHE, parallel=3):
    by_host = {}
    for url in urls:
        by_host.setdefault(urlsplit(url).hostname, []).append(url)
    with ThreadPoolExecutor(max_workers=parallel) as pool:
        jobs = [pool.submit(retrieve, h, links, root) for h, links in by_host.items()]
        for job in jobs:
            job.result()
