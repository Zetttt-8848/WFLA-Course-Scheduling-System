"""Acquire a redacted extract of Cornell's official FA26 JSON Class Roster API."""
from __future__ import annotations

from argparse import ArgumentParser
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import time
from urllib.request import Request, urlopen

GUIDE = "https://classes.cornell.edu/content/FA26/api-details"
ROOT = "https://classes.cornell.edu/api/2.0/"
INDEX = ROOT + "config/subjects.json?roster=FA26"
CAREERS = ROOT + "config/acadCareers.json?roster=FA26"
SUBJECT = ROOT + "search/classes.json?roster=FA26&subject="
SCHOOL = "cornell.edu"


def _extract(rec, keys):
    return {k: rec[k] for k in keys.split()}


def strip_records(classes):
    """Whitelist only scheduling codes, units, and the presence of catalog restrictions."""
    out = []
    for c in classes:
        course = _extract(c, "crseId crseOfferNbr subject catalogNbr acadCareer acadGroup")
        course["flags"] = [k for k in ("catalogPrereq", "catalogCoreq", "catalogPrereqCoreq",
                                       "catalogPermission", "catalogEnrollmentPriority",
                                       "catalogForbiddenOverlaps") if c.get(k)]
        groups = course["groups"] = []
        for g in c["enrollGroups"]:
            group = _extract(g, "unitsMinimum unitsMaximum componentsOptional componentsRequired "
                                "sessionCode sessionBeginDt sessionEndDt")
            group["combinations"] = [_extract(a, "subject catalogNbr type")
                                     for a in g["simpleCombinations"]]
            sections = group["sections"] = []
            for s in g["classSections"]:
                section = _extract(s, "ssrComponent section classNbr campus location startDt endDt "
                                      "addConsent isComponentGraded instructionMode openStatus")
                section["notes_present"] = bool(s.get("notes"))
                section["meetings"] = [_extract(m, "classMtgNbr timeStart timeEnd startDt endDt pattern")
                                       for m in s["meetings"]]
                sections.append(section)
            groups.append(group)
        out.append(course)
    return out


def _get(url):
    if url not in (INDEX, CAREERS) and not (url.startswith(SUBJECT) and
                             re.fullmatch(r"[A-Z0-9]+", url[len(SUBJECT):])):
        raise ValueError("Unexpected URL")
    for attempt in range(3):
        # Cornell documents at most one request per second, including retries.
        time.sleep(1.1 + attempt * 3)
        try:
            req = Request(url, headers={"User-Agent": "University timetable research/1.0"})
            with urlopen(req, timeout=25) as resp:
                blob = resp.read()
            data = json.loads(blob)
        except (OSError, ValueError) as exc:
            if attempt == 2 or getattr(exc, "code", None) in (401, 403, 429):
                raise
            continue
        if data["status"] != "success":
            raise ValueError(f"Roster API returned failure for {url}")
        return {"url": url, "retrieved": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "sha256": sha256(blob).hexdigest()}, data["data"]


def save(path, meta, facts):
    value = json.dumps({"source": meta, "facts": facts}, ensure_ascii=False)
    if "@" in value:
        raise ValueError("Unexpected possible contact information")
    path.write_text(value, "utf8")


def fetch(cache):
    cache.mkdir(parents=True, exist_ok=True)
    idx = cache / "index.json"
    if not idx.exists():
        meta, data = _get(INDEX)
        save(idx, meta, [s["value"] for s in data["subjects"]])
    careers = cache / "careers.json"
    if not careers.exists():
        meta, data = _get(CAREERS)
        save(careers, meta, {"acadCareers": [_extract(r, "value descr")
                                            for r in data["acadCareers"]]})
    subjects = json.loads(idx.read_text("utf8"))["facts"]
    failed = []
    for n, sub in enumerate(subjects, 1):
        if not re.fullmatch(r"[A-Z0-9]+", sub):
            raise ValueError("Unexpected subject")
        path = cache / (sub + ".json")
        if path.exists():
            continue
        try:
            meta, data = _get(SUBJECT + sub)
            save(path, meta, strip_records(data["classes"]))
            print(n, len(subjects), sub, len(data["classes"]), flush=True)
        except (ValueError, OSError, KeyError, TypeError) as exc:
            if getattr(exc, "code", None) in (401, 403, 429):
                raise
            print("Failed", sub, str(exc)[:100], flush=True)
            failed.append(sub)
            if len(failed) >= 5:
                break
    if failed:
        raise ValueError(f"Review the missing subjects: {failed}")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    fetch(parser.parse_args().cache)
