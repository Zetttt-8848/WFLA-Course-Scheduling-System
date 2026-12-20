"""Extract six Ann Arbor economics sample paths and expose term-by-term joins."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import date
from pathlib import Path
import re
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from urllib.robotparser import RobotFileParser

from ...model import BASE, clean, digest, packed, read_json, write_json
from ...plans.collect import AGENT, candidates, read
from ...verify import require
from .rules import BY_PAGE, CREDITS, LINKS, LOCATORS, PDF, RULES

VERSION = "michigan-economics-plans-v1"
SCHOOL = "umich.edu"
CACHE = Path("tmp/catalogs")
RELEASE = BASE / "pathways/michigan/plans.json"
SEAL = "fdf112714698a678deae32e6f0477da33cbaa00f1d4ee90ff0d2b85650138f56"
NAMES = ["basic", "intermediate", "advanced", "junior_semester_abroad",
         "junior_year_abroad", "late_start_or_junior_transfer"]


def program():
    record, = [r for r in candidates(SCHOOL) if r["name"] == "Economics"]
    return record["program_id"]


def retrieve(cache):
    require(not cache.resolve().is_relative_to(BASE), "public PDFs stay outside release")
    cache.mkdir(exist_ok=True, parents=True)
    host = "lsa.umich.edu"
    robot = RobotFileParser()
    try:
        robot.parse(read("https://" + host + "/robots.txt", host).decode("utf-8").splitlines())
    except HTTPError as exc:
        if exc.code != 404:
            raise
        robot.parse([])
    for key, (name, expected) in PDF.items():
        if (cache / name).exists():
            continue
        url = LINKS[key]
        require(robot.can_fetch(AGENT, url), "access restricted")
        time.sleep(max(3, robot.crawl_delay(AGENT) or 0))
        req = Request(url, headers={"User-Agent": AGENT + "/1.0 (undergraduate catalog research)"})
        with urlopen(req, timeout=45) as resp:
            require(resp.status == 200 and resp.geturl() == url, "unexpected source")
            raw = resp.read(8_000_001)
        require(digest(raw) == expected, "new PDF requires review")
        (cache / name).write_bytes(raw)


def credit_checks(doc):
    for page, codes in BY_PAGE.items():
        body = clean(doc[page - 1].get_text())
        for code in codes:
            start = re.search(r"\b" + code + r"\. [A-Z]", body)
            require(start, "missing course heading " + code)
            window = body[start.end():start.end() + 500]
            found = re.search(r"\((\d)(?:; (\d) in the half-term)?\)\.", window)
            require(found is not None, "missing credit value")
            c = CREDITS[code]
            require([int(n) if n else None for n in found.groups()] == [c["full_term"], c["half_term"]],
                    "course credit change " + code)


def cell(code):
    if code in RULES["sample_key"] and code in {"3E", "4E", "3E*"}:
        return {"elective": code}
    full = code.replace(":", " ")
    require(full in CREDITS, "unknown sample code")
    return {"code": full}


def parse_page(page, page_number):
    # Coordinates are points on two reviewed 792 x 612 pages, locked to the source hash.
    words = page.get_text("words", sort=False)
    require(round(page.rect.width) == 792 and round(page.rect.height) == 612, "unexpected dimensions")
    headings = [(t[0], t[4].lower()) for t in words if 65 < t[1] < 95 and t[4] in ("Fall", "Winter")]
    years = [(t[1], int(t[4])) for t in words if t[0] < 45 and t[4] in set("1234")]
    require([s for _, s in headings] == ["fall", "winter"] * 3, "column headers")
    require([n for _, n in years] == [1, 2, 3, 4], "year headers")
    plans = []
    for j in range(3):
        name = NAMES[3 * (page_number - 1) + j]
        periods = [{"year": y, "season": season, "items": [], "abroad": False}
                   for y in range(1, 5) for season in ("fall", "winter")]
        plans.append({"id": name, "page": page_number, "pair": j + 1,
                      "sequence_label": name if page_number == 1 else None, "terms": periods})
    for i, (x, y, _, _, word, *_) in enumerate(words):
        if not 96 <= y <= 452 or word not in {"ECON", "MATH", "STATS", "ABROAD"}:
            continue
        col = min(range(6), key=lambda j: abs(x - headings[j][0]))
        axis, year = min(years, key=lambda t: abs(t[0] - y))
        require(abs(axis - y) < 40 and abs(x - headings[col][0]) < 35, "misaligned row or column")
        target = plans[col // 2]["terms"][2 * (year - 1) + col % 2]
        if word == "ABROAD":
            target["abroad"] = True
            continue
        number = words[i + 1]
        require(abs(number[1] - y) < 2 and 15 < number[0] - x < 65, "misaligned code")
        target["items"].append(cell(word + ":" + number[4] if number[4].isdigit() else number[4]))
    return plans


def describe(plans):
    terms = [s for p in plans for s in p["terms"]]
    items = [v for s in terms for v in s["items"]]
    codes = [i["code"] for i in items if "code" in i]
    return {"directory": len(candidates(SCHOOL)), "linked_directory_ids": 1, "example_count": len(plans),
            "years_shown": len({s["year"] for s in terms}), "term_cells": len(terms),
            "term_cells_with_codes": sum(any("code" in i for i in s["items"]) for s in terms),
            "terms_abroad": sum(s["abroad"] for s in terms),
            "empty_cells": sum(not s["abroad"] and not s["items"] for s in terms),
            "items": len(items), "course_occurrences": len(codes), "different_codes": len(set(codes)),
            "known_credit_codes": sum(bool(CREDITS[c]) for c in set(codes)),
            "occurrences_with_credit": sum(bool(CREDITS[c]) for c in codes),
            "elective_markers": dict(Counter(t["elective"] for t in items if "elective" in t)),
            "plans_with_numbered_course_each_year": sum(
                len({t["year"] for t in p["terms"] if any("code" in i for i in t["items"])}) == 4
                for p in plans), "modeled_programs": None, "tested_programs": None}


def build(out, cache, refresh=False):
    import pymupdf
    require(not out.exists(), "choose a new output file")
    if refresh:
        retrieve(cache)
    for key, (name, expected) in PDF.items():
        require(digest((cache / name).read_bytes()) == expected, "new " + key + " version requires review")
    with pymupdf.open(cache / PDF["annual"][0]) as doc:
        credit_checks(doc)
    with pymupdf.open(cache / PDF["paths"][0]) as doc:
        plans = [p for index, page in enumerate(doc, 1) for p in parse_page(page, index)]
    sources = {key: {"url": url, "accessed": "2026-12-20", "locator": LOCATORS[key][1],
                     "edition": LOCATORS[key][0], "sha256": PDF[key][1] if key in PDF else None,
                     "method": "public_pdf" if key in PDF else "public_page_manual_review"}
               for key, url in LINKS.items()}
    data = {"schema": VERSION, "school_id": SCHOOL, "program_id": program(), "sources": sources,
            "rules": RULES, "listing_credits": CREDITS, "examples": plans, "summary": describe(plans)}
    out.parent.mkdir(exist_ok=True, parents=True)
    write_json(out, data)


def load_paths(path=RELEASE):
    """Return a fresh copy with examples, rule versions, credit provenance and counts."""
    require(digest(path.read_bytes().replace(b"\r\n", b"\n")) == SEAL, "unreviewed data")
    return read_json(path)


def term_options(year, season="fall", *, available_codes=None):
    """Keep one bundle per path, including blank and abroad terms. No substitution or credit assumptions."""
    if type(year) is not int or year not in range(1, 5) or season not in ("fall", "winter"):
        raise ValueError("expected year 1 to 4 and season fall or winter")
    if isinstance(available_codes, (str, bytes)):
        raise ValueError("expected an iterable of exact codes")
    available = set(available_codes) if available_codes is not None else None
    data = load_paths()
    for example in data["examples"]:
        target, = [t for t in example["terms"] if (t["year"], t["season"]) == (year, season)]
        courses = [i["code"] for i in target["items"] if "code" in i]
        credits = {c: data["listing_credits"][c] for c in courses}
        yield {"school_id": SCHOOL, "program_id": data["program_id"], "path_id": example["id"],
               "page": example["page"], "pair": example["pair"], "year": year, "season": season,
               "abroad": target["abroad"], "items": target["items"], "codes": courses, "credits": credits,
               "unknown_credit_codes": [c for c in courses if not credits[c]],
               "available": None if available is None else [c for c in courses if c in available],
               "not_observed": None if available is None else [c for c in courses if c not in available]}


def verify(path=RELEASE):
    record = load_paths(path)
    require(record["schema"] == VERSION and record["school_id"] == SCHOOL and
            record["program_id"] == program(), "program identity")
    for key, src in record["sources"].items():
        date.fromisoformat(src["accessed"])
        require(src["url"] == LINKS[key], "URL change")
        if key in PDF:
            require(src["sha256"] == PDF[key][1], "PDF version")
    plans = record["examples"]
    require([p["id"] for p in plans] == NAMES, "plan identity")
    require(record["rules"] == RULES and record["listing_credits"] == CREDITS, "rules version")
    codes = set()
    for p in plans:
        require([(t["year"], t["season"]) for t in p["terms"]] ==
                [(y, s) for y in range(1, 5) for s in ("fall", "winter")], "term order")
        for t in p["terms"]:
            for item in t["items"]:
                if "code" in item:
                    codes.add(item["code"])
                else:
                    require(item["elective"] in ("3E", "3E*", "4E"), "elective marker")
                    require(item["elective"] != "3E*" or t["abroad"], "transfer context")
    require(codes == set(CREDITS), "code references")
    summary = describe(plans)
    require(summary == record["summary"], "count mismatch")
    return summary


def progress_rows():
    yield {"school_id": SCHOOL, "term": "undated_examples_and_2025-26_bulletin",
           "scenario_id": "economics_year_term_examples", "run_id": VERSION,
           "status": "reference_only", "evidence_type": "real_partial", "coverage": load_paths()["summary"],
           "blocker": "undated_paths_listing_credits_not_actual_registration",
           "artifact_path": "university/catalogs/pathways/michigan/plans.json"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--cache", type=Path, default=CACHE)
    parser.add_argument("--fetch", action="store_true")
    args = parser.parse_args()
    if args.out:
        build(args.out, args.cache, args.fetch)
    elif args.fetch:
        parser.error("--out required")
    print(packed(verify(args.out or RELEASE)))
