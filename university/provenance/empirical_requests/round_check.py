"""Optional live checks of five public report and College guidance pages."""

from __future__ import annotations

import argparse
from html.parser import HTMLParser
from urllib.request import Request, urlopen

from .rounds import load, require


class PublicText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hidden = 0
        self.chunks = []

    def handle_starttag(self, tag, attrs):
        if tag in ("style", "script", "noscript"):
            self.hidden += 1

    def handle_endtag(self, tag):
        if tag in ("style", "script", "noscript"):
            self.hidden -= 1

    def handle_data(self, data):
        if not self.hidden:
            self.chunks.append(data)


def check(text, markers):
    parser = PublicText()
    parser.feed(text)
    page = " ".join(" ".join(parser.chunks).split()).casefold()
    for marker in markers:
        require(marker.casefold() in page, f"Changed marker {marker!r}")


def pages(x):
    c, d = x["chicago"], x["dartmouth"]
    s, g = c["approximate_scale"], d["govt5"]
    yield c["early"], ["September 17, 2010", f"{s['undergraduates']:,} undergraduate",
                       f"{s['bids']:,} course bids", f"{s['sections']:,} separate sections",
                       "two alternate sections", "eight hours", "three times", "After class year"]
    yield c["later"], ["April 20, 2017", "number-one bid", "equally", "randomly"]
    yield c["continuing"], ["ten courses", "multiple sections", "auto-enrollment"]
    yield c["revisions"], ["ten classes", "Complete Registration", "not first-come"]
    yield d["news"], ["January 14, 2005", "Government 5", "five students left",
                      f"more than {g['early_queue_strictly_above']}", f"{g['reported_enrolled']} enrolled",
                      f"{d['econ1'][0]} students", f"{d['econ21'][0]} others",
                      "Eighty-five percent", "seven percent", "eight percent"]


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--fetch", action="store_true", required=True)
    p.parse_args()
    for url, markers in pages(load()):
        request = Request(url, headers={"User-Agent": "WFLA-public-report-check/1.0"})
        with urlopen(request, timeout=35) as response:
            check(response.read(2_000_000).decode("utf8"), markers)
        print("Checked", url)
