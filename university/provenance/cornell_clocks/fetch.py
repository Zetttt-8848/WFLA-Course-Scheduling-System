"""Fetch the historical public FA19 roster one subject at a time. Never link to anonymous graph data."""

from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import time
from urllib.request import Request, urlopen

GUIDE = "https://classes.cornell.edu/content/FA19/api-details"
ROOT = "https://classes.cornell.edu/api/2.0/"
INDEX = ROOT + "config/subjects.json?roster=FA19"
SEARCH = ROOT + "search/classes.json?roster=FA19&subject="


def _pick(row, keys):
    return {k: row[k] for k in keys.split()}


def _facts(rows):
    out = []
    for row in rows:
        item = _pick(row, "subject catalogNbr acadCareer crseId crseOfferNbr")
        item["groups"] = groups = []
        for g in row["enrollGroups"]:
            group = _pick(g, "sessionCode sessionBeginDt sessionEndDt")
            group["sections"] = sections = []
            for s in g["classSections"]:
                section = _pick(s, "ssrComponent classNbr campus location startDt endDt instructionMode")
                section["meetings"] = [_pick(m, "classMtgNbr timeStart timeEnd startDt endDt pattern")
                                       for m in s["meetings"]]
                sections.append(section)
            groups.append(group)
        out.append(item)
    return out


def _pull(url):
    # API documentation caps usage at one request per second, retries included.
    for attempt in range(3):
        time.sleep(1.2 + 3 * attempt)
        try:
            request = Request(url, headers={"User-Agent": "University scheduling public aggregate study/1.0"})
            with urlopen(request, timeout=25) as r:
                raw = r.read(20_000_000)
            result = json.loads(raw)
            if result["status"] != "success":
                raise RuntimeError("Historical API error")
            return result["data"], sha256(raw).hexdigest()
        except (ValueError, OSError) as e:
            if getattr(e, "code", None) in {401, 403, 405, 429} or attempt == 2:
                raise
    raise RuntimeError("Unexpected response")


def _save(out, url, checksum, facts):
    text = json.dumps(dict(url=url, retrieved=datetime.now(timezone.utc).isoformat(timespec="seconds"),
                           raw_sha256=checksum, facts=facts), ensure_ascii=False)
    if "@" in text:
        raise ValueError("Unexpected field")
    with out.open("x", encoding="utf8", newline="\n") as stream:
        stream.write(text + "\n")


def fetch(folder):
    """Use a dedicated local cache. Only public metadata is retained for offline checks."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    index = folder / "_subjects.json"
    if not index.is_file():
        obj, checksum = _pull(INDEX)
        _save(index, INDEX, checksum, [s["value"] for s in obj["subjects"]])
    codes = json.loads(index.read_text("utf8"))["facts"]
    if len(codes) != len(set(codes)) or any(not re.fullmatch("[A-Z0-9]{1,10}", c) for c in codes):
        raise ValueError("Check subject codes")
    failed = []
    for number, code in enumerate(codes, start=1):
        dest = folder / ("subject_" + code + ".json")
        if dest.exists():
            continue
        try:
            obj, checksum = _pull(SEARCH + code)
            _save(dest, SEARCH + code, checksum, _facts(obj["classes"]))
        except (OSError, ValueError, KeyError, RuntimeError) as e:
            if getattr(e, "code", None) in {401, 403, 405, 429}:
                raise
            print("Unavailable", code, type(e).__name__, flush=True)
            failed.append(code)
            if len(failed) >= 5:
                break
        if number % 10 == 0 or number == len(codes):
            print("Processed", number, "of", len(codes), flush=True)
    if failed:
        raise ValueError("Incomplete source coverage for " + ", ".join(failed))


if __name__ == "__main__":
    from argparse import ArgumentParser
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("local_cache", type=Path)
    fetch(parser.parse_args().local_cache)
