"""Check source decisions for any reviewed school against the original unresolved CSV."""
from __future__ import annotations

import argparse
from collections import Counter
import csv
import re
from urllib.parse import urlsplit

from ...model import packed, read_json, read_rows
from ...verify import require
from ..reach13 import coverage as baseline
from . import cohort

FOLDER = cohort.ROOT / "reviews"
EVIDENCE, NAMED, SAMPLE, YEAR, FOUR = baseline.METRICS
REVIEWED = "2026-12-27"
PERIODS = ("current", "historical", "future", "cohort", "undated")
METHODS = {"reader", "index", "page", "http_404"}
USAGE = {"evidence", "context", "excluded"}


def validate_reference(ref, school, row):
    required = {"use", "url", "via", "period", "edition", "section", "observation"}
    require(required <= ref.keys() <= required | {"sha256", "codes", "sample"}, "source schema")
    link = urlsplit(ref["url"])
    require(link.scheme == "https" and link.hostname and not link.username and not link.password and not link.port and
            (link.hostname == school or link.hostname.endswith("." + school)) and
            all(c not in ref["url"] for c in "\\<>\r\n\t ") and
            not re.search(r"(?i)(?:/|^)(?:login|signin|shibboleth|auth)(?:/|$)", link.path),
            "official source required")
    require(ref["section"].strip() and ref["observation"].strip(), "missing observation or locator")
    via = ref["via"]
    require(via in METHODS and ref["use"] in USAGE, "source type")
    require((via == "page") == ("sha256" in ref), "raw digest provenance")
    if via == "page":
        require(re.fullmatch("[0-9a-f]{64}", ref["sha256"]), "source digest")
    if via == "http_404":
        require(ref["use"] == "excluded", "missing page cannot supply evidence")
    period, edition = ref["period"], ref["edition"]
    require(period in PERIODS and (period == "undated") == (edition is None), "missing or spurious edition")
    if period == "current":
        require(edition in {"2026-27", "2026-fall"}, "explicit edition required")
    elif period == "historical":
        require(re.fullmatch(r"(19|20)\d\d(?:-(?:\d\d|spring|summer|fall))?", edition)
                and int(edition[:4]) < 2026, "historical date")
    elif period == "future":
        require(re.fullmatch(r"20\d\d-(?:spring|summer|fall)", edition)
                and int(edition[:4]) > 2026, "future date")
    elif period == "cohort":
        require(re.fullmatch(r"20\d\d-(?:spring|summer|fall)-onward", edition)
                and int(edition[:4]) < 2026, "cohort date")
    codes = ref.get("codes", [])
    if "codes" in ref:
        require(ref["use"] == "evidence" and len(set(codes)) == len(codes) >= 2 and
                all(isinstance(c, str) and re.search("[A-Za-z]", c) and re.search("[0-9]", c) for c in codes),
                "course witness requires two distinct codes")
        require(row["counts"][NAMED] is not None, "unreviewed school metric")
    if "sample" in ref:
        pairs = set()
        require(ref["use"] == "evidence" and len(ref["sample"]) >= 2 and
                all(row["counts"][m] is not None for m in (SAMPLE, YEAR, FOUR)), "sample evidence scope")
        for year, term, code in ref["sample"]:
            require(type(year) is int and 1 <= year <= 9 and term in {"fall", "winter", "spring", "summer"}
                    and (year, term) not in pairs and code in codes, "year, term and course witness required")
            pairs.add((year, term))


def metrics(ref):
    if ref["use"] != "evidence":
        return ()
    names = [EVIDENCE]
    if ref.get("codes"):
        names.append(NAMED)
    if ref.get("sample"):
        names.extend((SAMPLE, YEAR))
        if {year for year, _, _ in ref["sample"]} >= {1, 2, 3, 4}:
            names.append(FOUR)
    return tuple(names)


def validate(rows, school, expected, prior):
    remaining = {r["program_id"]: r for r in expected if r["school_id"] == school}
    require(len(remaining) == cohort.GAPS[school], "wrong cohort")
    for item in rows:
        required = {"program_id", "name", "decision", "finding", "reviewed", "references"}
        require(required <= item.keys() <= required | {"overlap"}, "review schema")
        original = remaining.pop(item["program_id"], None)
        require(original and original["name"] == item["name"], "ID, name or school mismatch")
        require(item["reviewed"] == REVIEWED and item["finding"].strip(), "review metadata")
        refs = item["references"]
        require(refs and len({r["url"] for r in refs}) == len(refs), "missing or duplicate source")
        for ref in refs:
            validate_reference(ref, school, prior)
        decision = item["decision"]
        require(decision in {"linked", "excluded", "unresolved"} and
                (decision == "linked") == any(metrics(r) for r in refs), "unsupported program decision")
        if decision == "excluded":
            require(any(r["use"] == "excluded" for r in refs), "rejection reason required")
    require(not remaining, "incomplete school")
    return rows


def read(schools=None):
    requested = tuple(cohort.GAPS if schools is None else schools)
    require(requested and len(set(requested)) == len(requested) and set(requested) <= cohort.GAPS.keys(),
            "unknown or repeated school")
    with cohort.FILE.open(encoding="utf-8", newline="") as fp:
        expected = list(csv.DictReader(fp))
    prior = {row["school_id"]: row for row in read_json(baseline.SNAPSHOT)["schools"]}
    result = {}
    for school in requested:
        rows = read_rows(FOLDER / (school.removesuffix(".edu") + ".jsonl"))
        validate(rows, school, expected, prior[school])
        for item in rows:
            result[item["program_id"]] = item
    return result


def summarize(items):
    rows = list(items)
    refs = [ref for r in rows for ref in r["references"]]
    counts = Counter(r["decision"] for r in rows)
    periods = Counter()
    for row in rows:
        active = {r["period"] for r in row["references"] if metrics(r)}
        if active:
            periods[next(p for p in PERIODS if p in active)] += 1
    return {"reviewed": len(rows), "decisions": dict(counts), "linked_periods": dict(periods),
            "urls": len({r["url"] for r in refs}), "references": len(refs),
            "added": {m: sum(any(m in metrics(ref) for ref in r["references"]) for r in rows)
                      for m in baseline.METRICS}}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--school", action="append", choices=cohort.GAPS)
    cli.add_argument("--deep", action="store_true")
    args = cli.parse_args()
    if args.deep:
        cohort.verify()
    available = sorted(path.stem + ".edu" for path in FOLDER.glob("*.jsonl"))
    rows = read(args.school or available)
    print(packed(summarize(rows.values())))


if __name__ == "__main__":
    main()
