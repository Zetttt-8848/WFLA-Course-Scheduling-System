"""Retrieve only public same-site undergraduate handbook diagrams and degree sheets."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from time import sleep
from urllib.error import HTTPError
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser

from ...model import BASE, clean, digest
from ...plans.collect import AGENT, read
from ...verify import require
from ..fetch import CACHE, fetch, load

DUFFIELD = "https://www.duffield.cornell.edu/"
ACADEMIC = "https://engineering.vanderbilt.edu/academics/undergraduate/academic-services/"
CDN = "https://cdn.vanderbilt.edu/vu-sub/wp-content/uploads/sites/282/2026/07/24151728/"
# Two public attachments lead from the engineering site to the university CDN.
CANONICAL = {
    ACADEMIC + "26-27-chemical-engineering-prerequisite-sheets/":
        CDN + "26-27-Chemical-Engineering-Prerequisite-Sheets.pdf",
    ACADEMIC + "2026-2027-chemical-engineering-roadmap/":
        CDN + "2026-2027-Chemical-Engineering-Roadmap.pdf",
}
PAGES = {
    "flowcharts": DUFFIELD + "advising/choose-your-academic-pathway/engineering-major-flowcharts/",
    "handbook": DUFFIELD + "engineering-undergraduate-handbook/",
    "affiliation": DUFFIELD + "advising/choose-your-academic-pathway/",
    "sheets": ACADEMIC,
    "incoming": ACADEMIC + "first-year-information/",
    "tufts": "https://students.tufts.edu/academic-advising-and-undergraduate-studies/"
             "undergraduate-advising/engineering-advising/engineering-degree-sheets",
    "rules": "https://students.tufts.edu/academic-advising-and-undergraduate-studies/"
             "guidance-academic-policies-engineering",
}
ASSETS = {"flowcharts": ("www.duffield.cornell.edu", ".jpg", b"\xff\xd8\xff"),
          "sheets": ("cdn.vanderbilt.edu", ".pdf", b"%PDF-")}


def text(node):
    return clean(" ".join(node.itertext()))


def doc(cache, key):
    from lxml import html
    return html.fromstring(load(cache, PAGES[key]).decode("utf8"))


def links(cache, key):
    for pos, a in enumerate(doc(cache, key).xpath("//a[@href]"), 1):
        label, href = text(a), urljoin(PAGES[key], a.get("href"))
        if key == "sheets" and label.startswith("2026-2027 ") and label.endswith(("Sheets", "Roadmap)")):
            yield pos, label, CANONICAL.get(href, href)
        if key == "flowcharts" and label.endswith("flowchart") and "/2026/" in href:
            yield pos, label, href


def local(cache, url):
    parts = urlsplit(url)
    return Path(cache) / parts.hostname / (digest(url.encode()) + Path(parts.path).suffix)


def archive(cache, key):
    host, ext, magic = ASSETS[key]
    urls = [u for _, _, u in links(cache, key) if not local(cache, u).exists()]
    if not urls:
        return
    robot = RobotFileParser()
    try:
        robot.parse(read("https://" + host + "/robots.txt", host).decode("utf8").splitlines())
    except HTTPError as exc:
        if exc.code != 404:
            raise
        robot.parse([])
    for url in urls:
        parts = urlsplit(url)
        require(parts.netloc == host and parts.scheme == "https" and parts.path.endswith(ext)
                and not parts.query and not parts.fragment, "unexpected official asset")
        require(robot.can_fetch(AGENT, url), "robots.txt restriction")
        sleep(max(2, robot.crawl_delay(AGENT) or 0))
        raw = read(url, host)
        require(raw.startswith(magic), "unexpected file type")
        path = local(cache, url)
        path.parent.mkdir(parents=True, exist_ok=True)
        temp = path.with_suffix(".part")
        temp.write_bytes(raw)
        temp.replace(path)
        print(host, parts.path.rsplit("/", 1)[-1], len(raw), flush=True)


def download(cache=CACHE):
    require(not cache.resolve().is_relative_to(BASE), "local cache outside publication directory required")
    fetch(PAGES.values(), cache)
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = [pool.submit(archive, cache, k) for k in ASSETS]
        for job in jobs:
            job.result()


if __name__ == "__main__":
    download()
