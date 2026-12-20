"""Aggregate Rice's published registrations for a predefined set. No per-class counts."""
from __future__ import annotations

from argparse import ArgumentParser
import json
from pathlib import Path
import re

from .rice import DETAIL, _read, _text


def parse_limits(page):
    """Examine the section column only. Combined enrollments must not be added here."""
    fields = {_text(b): _text(b.parent).removeprefix(_text(b)).strip()
              for b in page.select("b")
              if _text(b) in {"Section Max Enrollment:", "Section Enrolled:", "Enrollment data as of:"}}
    label = fields.get("Section Max Enrollment:", "")
    cap = re.fullmatch(r"(\d+)(?: \(permission required\)(?: [A-Za-z ]+ Permission Required)?)?", label, re.I)
    value = fields.get("Section Enrolled:", "")
    if not cap or not value.isdecimal():
        return None
    stamp = fields.get("Enrollment data as of:", "")
    if not re.fullmatch(r"\d{1,2}-[A-Z]{3}-\d{4} \d{1,2}:\d\d[AP]M", stamp):
        raise ValueError("Review enrollment timestamp")
    return int(value), int(cap[1]), "permission required" in label.lower(), stamp


def collect(cache, subject):
    if not re.fullmatch("[A-Z]{2,8}", subject):
        raise ValueError("Invalid subject code")
    rows = json.loads((cache / (subject + ".json")).read_text("utf8"))["facts"]
    candidates = sorted((x for x in rows if any(re.search(r"\d+:\d\d[AP]M", s) for s in x["slots"])),
                        key=lambda x: x["ref"])
    directory = cache / "verified"
    save = directory / (subject + "-aggregate.json")
    if save.exists() or len(candidates) < 10 or len({x["ref"] for x in candidates}) != len(candidates):
        raise ValueError("Need at least ten distinct classes and a new destination")
    records = []
    numerator = denominator = 0
    for i, item in enumerate(candidates, 1):
        ref = item["ref"]
        src, page = _read(DETAIL + ref)
        expected = item["code"] + " (CRN: " + ref + ")"
        if expected not in {_text(h) for h in page.select("h2")}:
            raise ValueError("Course identity mismatch")
        reading = parse_limits(page)
        if reading is None:
            print("Unresolved maximum or count", ref, flush=True)
            continue
        n, cap, consent, stamp = reading
        numerator += n
        denominator += cap
        records.append(dict(ref=ref, source=src, section_max=cap,
                            permission_required=consent, as_of=stamp))
        print(subject, i, len(candidates), ref, flush=True)
    if len(records) < 10 or numerator < 10:
        raise ValueError("Insufficient disclosure group")
    directory.mkdir(exist_ok=True, parents=True)
    save.write_text(json.dumps({"subject": subject, "records": records, "calls": len(records),
                                "numerator": numerator, "denominator": denominator}), "utf8")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    parser.add_argument("subjects", nargs="+")
    args = parser.parse_args()
    for subject in args.subjects:
        collect(args.cache, subject)
