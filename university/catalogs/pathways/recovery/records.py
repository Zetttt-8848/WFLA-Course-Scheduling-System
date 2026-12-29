"""Record exact curriculum sources separately from rejected comparisons."""
from __future__ import annotations

from collections import Counter
import csv
from pathlib import Path
from urllib.parse import urlsplit

from ...model import BASE, digest, read_json, read_rows
from ...verify import require
from ..reach15 import coverage as baseline

ROOT = Path(__file__).resolve().parent
INPUT = ROOT.parent / "reach15" / "remaining.csv"
RECORDS = ROOT / "records.json"
SOURCES = ROOT / "sources.json"
SEALS = {"records.json": "00ce294a2d7f43348db64b4550a8f1a4e5a054448636de55c39c2c5a48a0eebe",
         "sources.json": "cac48e83c828b9c9c3b04ba91b5030a49760a14ed050f8a8d764a485e260b28e"}
ARTIFACT = "university/catalogs/pathways/recovery/README.md"
METRICS = baseline.METRICS
EVIDENCE, NAMED, SAMPLE, YEAR, FOUR = METRICS
LINKED = {"current", "historical"}
CHECKED = "2026-12-29"


def directory():
    """Use the original IDs, names and URLs, including the graduate row."""
    with INPUT.open(encoding="utf-8", newline="") as stream:
        gaps = list(csv.DictReader(stream))
    selected = {r["program_id"]: r for r in gaps}
    require(len(selected) == len(gaps) == 9, "expected all nine prior gaps")
    programs = {}
    for school in sorted({r["school_id"] for r in gaps}):
        for item in read_rows(BASE / "programs" / (school + ".jsonl")):
            pid = item["program_id"]
            require(pid not in programs and pid.startswith(school + "/p/"), "duplicate or foreign ID")
            programs[pid] = item
    for pid, gap in selected.items():
        require(pid in programs and programs[pid]["name"] == gap["name"]
                and programs[pid]["url"] == gap["directory_url"], "original identity changed")
    return selected, programs


def read():
    for path in (RECORDS, SOURCES):
        require(digest(path.read_text(encoding="utf-8").encode()) == SEALS[path.name],
                "reviewed source or facts changed " + path.name)
    return read_json(RECORDS), read_json(SOURCES)


def metrics(record):
    """A load-only sample and a curricular requirement cannot establish term codes together."""
    if record["decision"] not in LINKED:
        return ()
    result = [EVIDENCE]
    if len(set(record["codes"])) >= 2:
        result.append(NAMED)
    plan = record["plan"]
    if plan["kind"] == "sample":
        years = {plan["first_year"] + i // 2 for i, code in enumerate(plan["terms"]) if code}
        result.append(SAMPLE)
        if years:
            result.append(YEAR)
        if years >= {1, 2, 3, 4}:
            result.append(FOUR)
    return tuple(result)


def support(school=None):
    items, refs = read()
    for pid, record in items.items():
        if school and pid.partition("/")[0] != school:
            continue
        for metric in metrics(record):
            yield metric, pid, refs[record["primary"]]["url"]


def verify():
    items, refs = read()
    gaps, programs = directory()
    require(items.keys() == gaps.keys(), "recovery population drift")
    used = set()
    for pid, entry in items.items():
        name = entry["primary"]
        school = gaps[pid]["school_id"]
        active = entry["decision"] in LINKED
        require(active == bool(name) and entry["finding"].strip(), "invalid credit")
        expected = {"decision", "primary", "checks", "finding"}
        expected.update({"codes", "rules", "plan"} if active else {"comparison"})
        require(entry.keys() == expected and entry["decision"] in LINKED | {"excluded", "conflict"},
                "unreviewed fields or status")
        keys = entry["checks"] + ([name] if active else [])
        require(keys and len(set(keys)) == len(keys), "duplicate or empty references")
        for key in keys:
            ref = refs[key]
            url = urlsplit(ref["url"])
            require(url.scheme == "https" and url.hostname and url.hostname.endswith("." + school)
                    and not (url.username or url.password or url.query or url.fragment or url.port)
                    and ref["accessed"] == CHECKED, "unapproved source")
            used.add(key)
        if active:
            year = refs[name]["edition"]
            require(year in {"2026-27", "2025-26", "2008-10"} and
                    (entry["decision"] == "current") == (year == "2026-27"), "edition drift")
            plan = entry["plan"]
            terms = plan["terms"]
            require(plan["kind"] in {"load_only", "sample"} and
                    len(terms) == 2 * (5 - plan["first_year"]), "incomplete term projection")
            if plan["kind"] == "sample":
                require(sum(bool(v) for v in terms) >= 2 and
                        all(code is None or code in entry["codes"] for code in terms),
                        "sample code needs a matching curriculum row")
            else:
                require(all(type(v) in (int, float) and v > 0 for v in terms),
                        "invalid load-only record")
        else:
            other = entry["comparison"].get("other_id")
            if other:
                left, right = programs[pid], programs[other]
                require(other != pid and right["unit_ids"] == left["unit_ids"] and
                        left["name"] != right["name"], "comparison target changed")
                if school == "illinois.edu":
                    require(left["url"] == right["url"], "shared PDF target changed")
                else:
                    require(left["url"] != right["url"] and left["degree"] == right["degree"]
                            == "MPH/BS / BS/MPH", "degree metadata changed")
    require(used == refs.keys(), "orphan reference")
    return items


def summary(items):
    result = {}
    for period in ("current", "historical"):
        selected = [r for r in items.values() if r["decision"] == period]
        result[period] = {m: sum(m in metrics(x) for x in selected) for m in METRICS}
    return {"reviewed": len(items), "status": dict(sorted(Counter(
        r["decision"] for r in items.values()).items())), "by_period": result,
        "added": {m: sum(v[m] for v in result.values()) for m in METRICS}}


def progress_rows():
    items, refs = read()
    for school in sorted({pid.partition("/")[0] for pid in items}):
        local = {pid: r for pid, r in items.items() if pid.startswith(school + "/p/")}
        periods = sorted({refs[r["primary"]]["edition"] for r in local.values() if r["primary"]})
        term = periods[0] if len(periods) == 1 else ("mixed_editions" if periods else "review_2026-12-29")
        yield {"school_id": school, "term": term, "scenario_id": "directory_identity_review",
               "run_id": "program-source-review-16", "evidence_type": "real_partial",
               "status": "reference_only", "blocker": "no_individual_demand_or_capacity",
               "coverage": {**summary(local), "editions": periods, "checked": CHECKED},
               "artifact_path": ARTIFACT}
