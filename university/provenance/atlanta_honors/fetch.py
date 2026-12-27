"""Optional public guide text check with PyMuPDF. Keep only aggregate evidence."""

from __future__ import annotations

from hashlib import sha256
import re
from time import sleep
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, Request, build_opener
from urllib.robotparser import RobotFileParser

from .review import audit, load, require

AGENT = "University timetable research/1.0"
BASE = "https://honorsprogram.gatech.edu"


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise ValueError("Review public source redirect")


def download(url, delay, media):
    try:
        return _once(url, delay, media)
    except HTTPError:
        raise
    except OSError:
        return _once(url, delay + 5, media)


def _once(url, delay, media):
    sleep(delay)
    request = Request(url, headers={"User-Agent": AGENT})
    with build_opener(NoRedirect()).open(request, timeout=35) as response:
        require(response.status == 200 and response.geturl() == url and
                response.headers.get_content_type() == media, "Unexpected guide response")
        data = response.read(12000001)
        require(0 < len(data) <= 12000000, "Review source size")
        return data


def page_fields(number, text):
    tokens = [" ".join(row.split()) for row in text.splitlines()]
    ids = [item for item in tokens if re.fullmatch(r"[0-9]{5}", item)]
    labels = [int(item.split()[0]) for item in tokens if re.fullmatch(r"[0-9]+ HP seats", item)]
    required = any(item.lower().startswith("please note: you must register") for item in tokens)
    require(len(labels) <= 1, "Review page layout")
    return [number, ids, labels[0] if labels else None, required]


def extract(data, record, i, x):
    import pymupdf

    require(data.startswith(b"%PDF-") and sha256(data).hexdigest() == record["file_sha256"],
            "Guide changed. Preserve the published version.")
    with pymupdf.open(stream=data, filetype="pdf") as doc:
        require(len(doc) == record["pages"] and not doc.needs_pass, "Unexpected or locked guide")
        first = x["program_pages"][i]
        rows = [page_fields(j + 1, doc[j].get_text("text")) for j in range(first, len(doc))]
        require(rows == record["observations"], "Recheck the guide labels and companion links")
        # These time labels are inputs to the independent Mathematics comparison.
        for ref, (days, clock, building, room) in x["specifics"]["math_clocks"].items():
            page, = [r[0] for r in rows if ref in r[1]]
            text = " ".join(doc[page - 1].get_text("text").split())
            h, m = [int(t) for t in clock.split(":")]
            pattern = {"TR": "T/TH", "MW": "M/W", "F": "F"}[days]
            ampm = "PM" if h >= 12 else "AM"
            where = {"081": "Howey", "002": "Skiles", "166": "Clough"}[building]
            require(f"{pattern} {h % 12 or 12}:{m:02d} {ampm} {where} {room}" in text,
                    "Review guide time and place")
    return rows


def replay():
    x, data = load()
    audit(x, data)
    rules = RobotFileParser()
    rules.parse(download(BASE + "/robots.txt", 6, "text/plain").decode("utf8").splitlines())
    delay = max(6, 1 + (rules.crawl_delay(AGENT) or 0))
    rate = rules.request_rate(AGENT)
    if rate:
        delay = max(delay, rate.seconds + 1)
    for i, r in enumerate(data["editions"]):
        require(r["url"].startswith(BASE + "/sites/default/files/2026-04/") and
                rules.can_fetch(AGENT, r["url"]), "Review document access policy")
        raw = download(r["url"], delay, "application/pdf")
        rows = extract(raw, r, i, x)
        print(r["last_modified"], len(rows), sum(len(row[1]) for row in rows), flush=True)


if __name__ == "__main__":
    replay()
