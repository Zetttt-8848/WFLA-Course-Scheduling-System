"""Optional verification of six observed paragraphs against MIT's public HTML.

Only paragraph fingerprints and numeric observations are distributed. HTML is
processed in memory. A matching percentage in an unrelated article is insufficient.
"""

from __future__ import annotations

from hashlib import sha256
import re
from time import sleep
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from urllib.robotparser import RobotFileParser

from .bounds import load

CHECKS = {
    "faculty": {
        "ea89eebb55b2fae71f67063c6255bcc563f5d0e759ec5e6765a19f6cf398eb2a":
            ("tools", None, "first_year", None, "second_year"),
        "5acd084b9954b7148c78fbab402db9f384d39cb2dce93d7c69331e87c8c26d36":
            (None, "first_two"),
    },
    "news": {
        "8ece35b01be19697264d5ecfd429f9dfebc2c9e0ce4597597cbdc34555e86588": ("placed",),
        "609f0647bcb81ee82fded5e7ae4d691c7dcf4eedebebdde3d8f03881694af5fb": ("one", "two"),
        "7f546edfb73c010a65f9cc6d6dba19c8e17b79f046ee5aba4dfb228d5f27cb89": ("offer", "at_add"),
        "3957c3a3dfe4d814c027e48f3389873c0b0f0062460efe3d3f53aa1835512afb": ("survey", None),
    },
}
MAX_BYTES = 2_000_000


def extract(key, body):
    from bs4 import BeautifulSoup

    if key not in CHECKS or not isinstance(body, bytes) or not 0 < len(body) <= MAX_BYTES:
        raise ValueError("Invalid MIT source")
    html = body.decode("latin1" if key == "faculty" else "utf8")
    doc = BeautifulSoup(html, "html.parser")
    hits, values = set(), {}
    for tag in doc.find_all(["p", "li"]):
        text = " ".join(tag.get_text(" ", strip=True).split())
        fingerprint = sha256(text.encode("utf8")).hexdigest()
        if fingerprint not in CHECKS[key]:
            continue
        if fingerprint in hits:
            raise ValueError("Repeated source paragraph")
        hits.add(fingerprint)
        tokens = re.findall(r"([0-9]+)( ?percent|%)?", text)
        for label, (value, suffix) in zip(CHECKS[key][fingerprint], tokens, strict=True):
            if label is None:
                continue
            if label in values:
                raise ValueError("Repeated observation")
            values[label] = (int(value), "percent" if suffix else "people")
    if hits != set(CHECKS[key]):
        raise ValueError(f"{key} text or layout changed. Recheck the cited paragraphs.")
    return values


def verify(pages):
    observations = load()["observations"]
    if set(pages) != set(CHECKS):
        raise ValueError("Both MIT publications are required")
    for key in CHECKS:
        actual = extract(key, pages[key])
        expected = {name: (item["value"], item["unit"]) for name, item in observations.items()
                    if item["source"] == key}
        if actual != expected:
            raise ValueError(f"{key} published observations differ")


def fetch():
    """Read two public university articles, without following redirects or links."""
    class NoRedirect(HTTPRedirectHandler):
        def redirect_request(self, *args):
            raise ValueError("Redirect refused")

    agent = "WFLA-Course-Evidence/1.0"
    client = build_opener(NoRedirect())

    def read(url, max_size):
        with client.open(Request(url, headers={"User-Agent": agent}), timeout=60) as response:
            if response.status != 200 or response.geturl() != url:
                raise ValueError("Unexpected response")
            data = response.read(max_size + 1)
            if not 0 < len(data) <= max_size:
                raise ValueError("Unexpected document size")
            return data

    pages = {}
    for key, src in load()["sources"].items():
        url = src["url"]
        host = urlsplit(url).netloc
        if host not in {"web.mit.edu", "news.mit.edu"}:
            raise ValueError("Source outside MIT")
        try:
            rules = read("https://" + host + "/robots.txt", 262144)
        except HTTPError as error:
            if error.code != 404:
                raise
            rules = b""
        parser = RobotFileParser()
        parser.parse(rules.decode("utf8").splitlines())
        if not parser.can_fetch(agent, url):
            raise ValueError("Automated access disallowed")
        sleep(max(2, parser.crawl_delay(agent) or 0))
        pages[key] = read(url, MAX_BYTES)
    return pages
