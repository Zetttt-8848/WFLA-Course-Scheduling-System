"""Acquire Fall 2026 schedule facts from Columbia College Bulletin departments."""
from __future__ import annotations

from argparse import ArgumentParser
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import time
from urllib.request import Request, urlopen

SUFFIX = "/columbia-college/departments-instruction/"
INDEX = "https://bulletin.columbia.edu" + SUFFIX
SCHOOL = "columbia.edu"


def _text(tag):
    return " ".join(tag.get_text(" ", strip=True).split())


def sections(page, prior=()):
    """Discard all instructor/descriptive text and all individual section counts."""
    result, totals = [], {}
    for term in page.select("table.scheduletbl .unifyTerm"):
        label = _text(term)
        if not label.startswith("Fall 2026:"):
            continue
        course = label.split(":", 1)[1].strip()
        rows = iter(term.parent.find_next_siblings("tr"))
        header = [_text(cell) for cell in next(rows).select("td,th")]
        expected = ["Course Number", "Section/Call Number", "Times/Location",
                    "Instructor", "Points", "Enrollment"]
        if header != expected:
            raise ValueError(f"Changed bulletin schema {header!r}")
        for row in rows:
            if row.select_one(".unifyTerm"):
                break
            cells = row.select("td")
            if len(cells) != 6:
                raise ValueError(f"Unexpected number of cells in {course}")
            raw = _text(cells[5])
            m = re.fullmatch(r"(\d+)\s*/\s*(\d+)", raw)
            section_call = _text(cells[1])
            ref = section_call.split("/")[-1]
            if ref.isdecimal() and ref not in prior and m:
                pair = (int(m[1]), int(m[2]))
                if totals.setdefault(ref, pair) != pair:
                    totals[ref] = None
            result.append({
                "course": course, "display_code": _text(cells[0]),
                "section_call": section_call,
                "time_location": [" ".join(s.split()) for s in cells[2].stripped_strings],
                "points": _text(cells[4]),
                "enrollment_denominator": int(m[2]) if m else None,
            })
    pairs = [v for v in totals.values() if v is not None]
    n = sum(x for x, _ in pairs)
    aggregate = None
    if len(pairs) >= 10 and n >= 10:
        aggregate = {"calls": len(pairs), "numerator": n,
                     "denominator": sum(x for _, x in pairs)}
    return result, aggregate


def _get(slug=""):
    from bs4 import BeautifulSoup
    if slug and not re.fullmatch("[a-z0-9-]+", slug):
        raise ValueError("Invalid department key")
    url = INDEX + (slug + "/" if slug else "")
    for attempt in range(3):
        time.sleep(1.2 + attempt * 4)
        try:
            req = Request(url, headers={"User-Agent": "University timetable research/1.0"})
            with urlopen(req, timeout=30) as resp:
                blob = resp.read()
            html = BeautifulSoup(blob, "html.parser")
        except OSError as exc:
            if attempt == 2 or getattr(exc, "code", None) in (401, 403, 429):
                raise
            continue
        if "Columbia College" not in _text(html.title):
            raise ValueError("Unexpected institutional source")
        return {"url": url, "retrieved": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "sha256": sha256(blob).hexdigest()}, html


def _save(path, meta, facts):
    value = json.dumps({"source": meta, "facts": facts}, ensure_ascii=False)
    if "@" in value:
        raise ValueError("Unexpected possible contact information")
    path.write_text(value, "utf8")


def fetch(cache):
    cache.mkdir(parents=True, exist_ok=True)
    idx = cache / "index.json"
    if not idx.exists():
        meta, page = _get()
        slugs = sorted({a["href"][len(SUFFIX):].strip("/") for a in page.select("a[href]")
                        if a["href"].startswith(SUFFIX) and a["href"] != SUFFIX})
        if not slugs or not all(re.fullmatch("[a-z0-9-]+", s) for s in slugs):
            raise ValueError(f"Review department list {slugs}")
        _save(idx, meta, slugs)
    slugs = json.loads(idx.read_text("utf8"))["facts"]
    prior = set()
    for n, slug in enumerate(slugs, 1):
        path = cache / (slug + ".json")
        if path.exists():
            rows = json.loads(path.read_text("utf8"))["facts"]
        else:
            meta, page = _get(slug)
            rows, meta["aggregate"] = sections(page, prior)
            _save(path, meta, rows)
            print(n, len(slugs), slug, len(rows), flush=True)
        prior.update(row["section_call"].split("/")[-1] for row in rows)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    fetch(parser.parse_args().cache)
