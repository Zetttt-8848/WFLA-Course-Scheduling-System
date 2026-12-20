"""Read public Rice Fall Semester 2026 course schedules, excluding instructor data."""
from __future__ import annotations

from argparse import ArgumentParser
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT = "https://courses.rice.edu/courses/!SWKSCAT.cat"
LIST = ROOT + "?p_action=QUERY&p_term=202710&p_subj="
DETAIL = ROOT + "?p_action=COURSE&p_term=202710&p_crn="
SCHOOL = "rice.edu"


def _text(tag):
    return " ".join(tag.get_text(" ", strip=True).split())


def _read(url):
    from bs4 import BeautifulSoup
    if url != ROOT and not (url.startswith(LIST) and re.fullmatch("[A-Z0-9]+", url[len(LIST):])
                            or url.startswith(DETAIL) and re.fullmatch(r"\d+", url[len(DETAIL):])):
        raise ValueError("Not an official roster query")
    for retry in range(3):
        time.sleep(1.2 + retry * 3)
        request = Request(url, headers={"User-Agent": "University timetable research/1.0"})
        try:
            with urlopen(request, timeout=25) as response:
                body = response.read()
        except OSError as exc:
            if retry == 2 or isinstance(exc, HTTPError) and exc.code in (401, 403, 429):
                raise
            continue
        page = BeautifulSoup(body, "html.parser")
        titles = {_text(h) for h in page.select("h1,h2,h3")}
        empty = ("Course Schedule - Fall 26" in titles and
                 "No records found that match search criteria" in _text(page))
        if url != ROOT and "Course Schedule - Fall Semester 2026" not in titles and not empty:
            raise ValueError(f"Unexpected semester or no listing at {url}")
        return ({"url": url, "sha256": sha256(body).hexdigest(),
                 "retrieved": datetime.now(timezone.utc).isoformat(timespec="seconds")}, page)


def _save(path, src, records):
    text = json.dumps({"source": src, "facts": records}, ensure_ascii=False)
    if "@" in text:
        raise ValueError("Check unexpected contact information")
    path.write_text(text, "utf8")


def _listing(page):
    for row in page.select("tr"):
        crn = row.select_one("td.cls-crn")
        if crn is None:
            continue
        ref = _text(crn)
        if not re.fullmatch(r"\d{5}", ref):
            raise ValueError("Unexpected section code")
        mtg = row.select_one('td.cls-mtg [data-mtg-type="CLAS"]')
        yield dict(ref=ref, code=_text(row.select_one(".cls-crs")),
                   part=_text(row.select_one(".cls-ses")), units=_text(row.select_one(".cls-crd")),
                   slots=[_text(x) for x in mtg.select("div")] if mtg else [])


def fetch(cache):
    cache.mkdir(exist_ok=True, parents=True)
    idx = cache / "index.json"
    if not idx.exists():
        src, page = _read(ROOT)
        term = page.select_one('select[name=p_term] option[value="202710"]')
        if not term or _text(term) != "Fall Semester 2026":
            raise ValueError("Unexpected term code")
        codes = [a["value"] for a in page.select('select[name=p_subj_cd] option') if a["value"]]
        if not codes or len(codes) != len(set(codes)):
            raise ValueError("Unexpected subject list")
        _save(idx, src, codes)
    codes = json.loads(idx.read_text("utf8"))["facts"]
    failures = []
    for n, code in enumerate(codes, 1):
        if not re.fullmatch("[A-Z0-9]+", code):
            raise ValueError("Unexpected subject")
        path = cache / (code + ".json")
        if path.exists():
            continue
        try:
            src, page = _read(LIST + code)
            rows = list(_listing(page))
            if not rows and not re.search(r"\bno (?:courses|matches|results|records)\b",
                                          _text(page), flags=re.I):
                raise ValueError("No rows. Confirm the official search result.")
            _save(path, src, rows)
            print(n, len(codes), code, len(rows), flush=True)
        except (ValueError, OSError) as exc:
            if isinstance(exc, HTTPError) and exc.code in (401, 403, 429):
                raise
            print("Review", code, str(exc)[:150], flush=True)
            failures.append(code)
            if len(failures) >= 6:
                break
    if failures:
        raise ValueError(f"Missing subject responses: {failures}")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    fetch(parser.parse_args().cache)
