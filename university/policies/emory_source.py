"""Public NBB program PDF. Retain timetable facts and source coordinates only."""
import argparse
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import re
from urllib.robotparser import RobotFileParser

SOURCE = "https://nbb.emory.edu/documents/current-courses/2026-fall-3.16.26.pdf"
DAYS = {"TuTh": "TR", "MW": "MW", "W": "W", "Th": "R", "F": "F", "TBD": None, "": None}


def _span(token):
    if token == "TBD":
        return None, None
    h, m, k, n, suffix = re.fullmatch(r"(\d+)(?::(\d\d))?-(\d+):(\d\d)([ap]m)", token).groups()
    # The period marker applies to the end; only accept an unambiguous short class.
    end = (int(k) % 12 + (12 if suffix == "pm" else 0)) * 60 + int(n)
    options = [(int(h) % 12 + shift) * 60 + int(m or 0) for shift in (0, 12)]
    start, = (t for t in options if 0 < end - t <= 180)
    return tuple(f"{v // 60:02d}:{v % 60:02d}" for v in (start, end))


def page_rows(page):
    published = re.search(r"\(As of 03/(\d\d)/2026\)", page.get_text()).group(1)
    words = [(x, y, token) for x, y, _, _, token, *_ in page.get_text("words")
             if x < 150 or 433 < x < 536]
    anchors = sorted((y, token) for x, y, token in words if 132 <= x <= 140 and token.isdigit())
    course = None
    for y, sec in anchors:
        def col(x0, x1, sep=""):
            return sep.join(t for _, t in sorted((x, t) for x, v, t in words if x0 <= x < x1 and abs(v - y) < 2))
        key = re.match(r"^((?:NBB|PSYC|BIOL|ANT|LING|WGS) \d{3}[A-Z]*)\b", col(20, 131, " "))
        if key:
            course = key.group(1)
        elif not course or int(sec) <= 1:
            raise ValueError("Review course continuation")
        days, clock = col(433, 470), col(470, 536)
        start, end = _span(clock)
        issue = None
        if not DAYS[days]:
            issue = "tbd" if days == clock == "TBD" else "weekday_blank"
        if start and start >= "20:00":
            issue = "verify_meridiem"
        yield dict(page=page.number + 1, top=round(y), as_of=f"2026-03-{published}",
                   course=course, section=sec, days=DAYS[days], start=start, end=end,
                   published_clock=clock, warning=issue)


def extract(content):
    import pymupdf
    with pymupdf.open(stream=content, filetype="pdf") as pdf:
        if len(pdf) != 2 or any("NBB FALL 2026 COURSE OFFERINGS" not in p.get_text() for p in pdf):
            raise ValueError("Check Fall 2026 edition")
        rows = [r for p in pdf for r in page_rows(p)]
    return dict(school_id="emory.edu", term="2026-fall", source=SOURCE,
                retrieved=date.today().isoformat(), pdf_sha256=sha256(content).hexdigest(), rows=rows)


if __name__ == "__main__":
    import requests
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("target", type=Path)
    output = cli.parse_args().target
    policy = RobotFileParser()
    robots = requests.get("https://nbb.emory.edu/robots.txt", timeout=20)
    if robots.status_code != 404:
        robots.raise_for_status()
    policy.parse(robots.text.splitlines() if robots.ok else [])
    if not all(policy.can_fetch(who, SOURCE) for who in ("*", "GPTBot")):
        raise ValueError("Check robots")
    raw = requests.get(SOURCE, timeout=25)
    raw.raise_for_status()
    data = extract(raw.content)
    with output.open("x", encoding="utf8") as out:
        json.dump(data, out, indent=2)
        out.write("\n")
