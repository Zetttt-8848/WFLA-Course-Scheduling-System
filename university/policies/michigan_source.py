"""Recapture the public U-M CSP tables and exam schedule. No names or roster data."""
import argparse
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import re
import time
from urllib.parse import urljoin
from urllib.robotparser import RobotFileParser

FOLDER = "https://lsa.umich.edu/content/dam/csp-assets/course-lists/"
CSP = [FOLDER + "CSP%20Course%20List--%20Fall%202026.pdf",
       FOLDER + "CSP%20Course%20List%20-Fall-2026.pdf"]
EXAMS = "https://ro.umich.edu/calendars/final-exams/fall-2026"
COLOR = {(0.81, 0.89, 0.95): "auto_from_linked_discussion",
         (0.99, 0.9, 0.8): "partner_department"}
DAY = {"M": "M", "T": "T", "Tu": "T", "W": "W", "Th": "R", "F": "F"}


def _time(token):
    h, m, p = re.fullmatch(r"(1[0-2]|[1-9]):([0-5]\d) *(AM|PM)", token.strip().upper()).groups()
    return f"{int(h) % 12 + (12 if p == 'PM' else 0):02d}:{m}"


def _color(fills, y):
    colors = [tuple(round(v, 2) for v in f["fill"]) for f in fills
              if f["fill"] and f["fill"] != (1, 1, 1) and f["rect"][0] < 55 < f["rect"][2]
              and f["rect"][1] < y < f["rect"][3]]
    if not colors:
        return "unmarked"
    if len(colors) != 1 or colors[0] not in COLOR:
        raise ValueError("Review CSP legend")
    return COLOR[colors[0]]


def _extract(p):
    fills = p.get_drawings()
    if p.number == 2:
        for label, expected in (("Non-enrollment Section", "auto_from_linked_discussion"),
                                ("Partner Course", "partner_department")):
            box, = [b for b in p.search_for(label) if b.x0 < 55]
            if _color(fills, (box.y0 + box.y1) / 2) != expected:
                raise ValueError("Legend changed")
    words = [(x, y, tok.replace("\u200b", "")) for x, y, _, _, tok, *_ in p.get_text("words")
             if x < 402 or x >= 536]
    anchors = sorted((y, tok) for x, y, tok in words if 138 <= x < 143 and re.fullmatch(r"\d{5}", tok))
    for y, code in anchors:
        def col(low, high, lo=-1, hi=3, sep=""):
            group = sorted((round(r, 1), x, tok) for x, r, tok in words
                           if low <= x < high and lo <= r - y <= hi)
            return sep.join(t for _, _, t in group)

        course = col(44, 130, -7, sep=" ")
        if not re.fullmatch(r"[A-Z]+ \d{3}", course):
            raise ValueError("Check CSP course column")
        section, component = re.fullmatch(r"(\d{3})\((LEC|DIS|REC|SEM|LAB)\)", col(182, 240)).groups()
        mode = col(540, 555) or None
        if mode not in ("M", "P", None):
            raise ValueError("Check CSP mode column")
        intervals = []
        for lo, hi in [(-1, 3), (8, 13)]:
            days, hour = col(248, 300, lo, hi), col(303, 402, lo, hi)
            if days.endswith("/") and lo == -1:
                days += col(248, 300, 8, 13)
            if lo == 8 and not hour and (not days or col(248, 300).endswith("/")):
                continue
            start, end = map(_time, hour.split("-"))
            intervals.append(dict(days="".join(DAY[d] for d in days.split("/")), start=start, end=end))
        yield dict(page=p.number + 1, class_id=code, course=course, section=section, component=component,
                   mode_code=mode, legend=_color(fills, y + 5), intervals=intervals)


def csp_table(content):
    import pymupdf
    with pymupdf.open(stream=content, filetype="pdf") as pdf:
        if len(pdf) != 3:
            raise ValueError("Review page count")
        rows, versions = [], set()
        for page in pdf:
            page_text = " ".join(page.get_text().split())
            if "Fall 2026" not in page_text:
                raise ValueError("Check CSP edition")
            month, day = re.search(r"Updated (\d{2})/(\d{2})/2026", page_text).groups()
            versions.add(date(2026, int(month), int(day)).isoformat())
            rows.extend(_extract(page))
        updated, = versions
        if len(rows) != len(set(r["class_id"] for r in rows)) or len(rows) < 70:
            raise ValueError("Check CSP row count")
        return dict(updated=updated, sections=rows, pdf_sha256=sha256(content).hexdigest())


def exam_table(content):
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(content, "html.parser")

    def plain(tag):
        return " ".join(tag.get_text(" ", strip=True).split())

    if "Fall 2026 Final Exams" not in plain(soup):
        raise ValueError("Check exam edition")
    regular, special = [], []
    for i, tbl in enumerate(soup.select("table")):
        head, *rows = tbl.select("tr")
        expected = ["Monday Class Time", "Tuesday Class Time"][i] if i < 2 else "Course"
        if plain(head) != f"{expected} Exam Date Exam Time":
            raise ValueError("Check exam header")
        for row in rows:
            target, day, span = [plain(t) for t in row.select("th,td")]
            letter, n = re.fullmatch(r"(\w+), December (\d{2})", day).groups()
            when = date(2026, 12, int(n))
            if ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday")[when.weekday()] != letter:
                raise ValueError("Review exam date")
            start, end = map(_time, span.split("-"))
            item = dict(date=when.isoformat(), start=start, end=end)
            if i < 2:
                for token in target[:-3].split(" or "):
                    regular.append(dict(item, day="MT"[i], begins=_time(token + target[-2:])))
            else:
                course, sec, alt = re.fullmatch(
                    r"([A-Z]+ [0-9]{3})(?:\.(\d{3}))?( \(alternate\))?", target).groups()
                special.append(dict(item, course=course, section=sec, alternate=bool(alt)))
    return dict(regular=regular, special=special)


def collect():
    import requests
    policy = {}

    def get(url):
        key = urljoin(url, "/robots.txt")
        if key not in policy:
            raw = requests.get(key, timeout=20)
            if raw.status_code != 404:
                raw.raise_for_status()
            robot = RobotFileParser(key)
            robot.parse(raw.text.splitlines() if raw.ok else [])
            policy[key] = robot
        robot = policy[key]
        if not all(robot.can_fetch(who, url) for who in ("*", "GPTBot")):
            raise ValueError("Check site policy")
        time.sleep(max(1, robot.crawl_delay("*") or 0))
        r = requests.get(url, timeout=30)
        r.raise_for_status()
        return r.content

    tables = [dict(csp_table(get(url)), source=url) for url in CSP]
    exams = dict(exam_table(get(EXAMS)), source=EXAMS)
    return dict(school_id="umich.edu", term="2026-fall", retrieved=date.today().isoformat(),
                tables=tables, exams=exams)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path)
    target = cli.parse_args().output
    data = collect()
    with target.open("x", encoding="utf8") as out:
        json.dump(data, out, ensure_ascii=False, indent=2)
        out.write("\n")
