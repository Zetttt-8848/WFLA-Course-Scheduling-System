"""Check printed unit totals without guessing seasons or changing degree rules."""
from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
import re
import unicodedata

from ...model import BASE, digest, packed, read_json, read_rows
from ...verify import require
from . import usc

LOADS = usc.ROOT / "school_loads.json"
TABLE = usc.ROOT / "college.md"
CSV = usc.ROOT / "ordinal_semesters.csv"
DIGEST = "2708b53a4b2aff1f69e555a12d4cade57372b9a32fc4172c80c9593e6de53b4d"
WORDS = (*usc.ORDINALS, "FIVE")
IDENTITIES = {"BArch": ("Architecture (BArch)", "BArch", 5), "BSAS": ("Architectural Studies (BS)", "BS", 4),
              "BSA+IT": ("Architecture and Inventive Technologies (BS)", "BS", 4)}


def classify(term):
    """A declared interval includes many arithmetic possibilities. No choice is made here."""
    groups = term["unit_groups"]
    require(groups and all(len(g) == 3 and all(type(i) is int and i > 0 for i in g) and
                           g[1] >= g[0] for g in groups), "unsupported credit group")
    low = sum(lo * n for lo, _, n in groups)
    high = sum(hi * n for _, hi, n in groups)
    declared = term["units"]
    require(type(declared) is int and declared > 0, "invalid heading")
    state = "unexplained" if not low <= declared <= high else "equal" if low == high else "within_range"
    return dict(minimum=low, maximum=high, printed=declared, check=state, item_count=sum(g[2] for g in groups))


def checked(rows):
    """Separate the enrollment-directory identity from the school label and term evidence."""
    require(len(rows) == len(IDENTITIES) and {p["degree"] for p in rows} == IDENTITIES.keys(),
            "expected three school paths")
    catalog = {r["program_id"]: r for r in read_rows(BASE / "programs" / "usc.edu.jsonl")}
    for program in rows:
        title, degree, years = IDENTITIES[program["degree"]]
        record = catalog[program["program_id"]]
        require(record["name"] == title and record["degree"] == degree and program["edition"] == "2026-27"
                and program["source"].startswith("https://arch.usc.edu/bachelor-of-"),
                "mismatched school or program")
        terms = program["terms"]
        require([(t["year"], t["semester"]) for t in terms] ==
                [(y, s) for y in range(1, years+1) for s in (1, 2)], "ordinal terms incomplete")
        require(sum(classify(t)["printed"] for t in terms) == program["degree_units"],
                "printed term headings do not match degree total")
    candidate, = [p for p in rows if p["program_id"] == usc.PID]
    sample = usc.verify()
    require(candidate["source"] == sample["source"] and candidate["page_object_sha256"] == usc.PAGE_OBJECT
            and candidate["title"] == usc.TITLE and candidate["degree_units"] == sample["degree_units"],
            "supplement source mismatch")
    for term, example in zip(candidate["terms"], sample["terms"], strict=True):
        result = classify(term)
        require(result["check"] == "equal" and result["item_count"] == example["line_count"] and
                (term["year"], term["semester"], result["printed"]) ==
                (example["year"], example["semester"], example["units"]), "program load check differs")
    return rows


def verify():
    rows = read_json(LOADS)
    require(digest(packed(rows).encode()) == DIGEST, "changed school load observations")
    return checked(rows)


def summary(rows):
    terms = [classify(t) for p in rows for t in p["terms"]]
    return dict(school_id="usc.edu", edition="2026-27", plans=len(rows), semesters=len(terms),
                status=dict(sorted(Counter(t["check"] for t in terms).items())),
                unit_lines=sum(t["item_count"] for t in terms), named_season_claims=0, facts_sha256=DIGEST)


def norm(text):
    # Some unit labels contain an invisible formatting character between letters.
    return usc.visible("".join(ch for ch in text if unicodedata.category(ch) != "Cf"))


def unit_groups(content):
    """Exclude standalone footnotes. Count a single choice once and keep elective ranges."""
    groups = Counter()
    footnotes = alternatives = 0
    lines = [norm(part) for part in re.split(r"</p>|<br\s*/?>|</li>", content, flags=re.I)]
    for line in filter(None, lines):
        if line.startswith("*"):
            require(re.match(r"\*+(?:ARCH|PHYS)\b", line), "unrecognized term note")
            footnotes += 1
            continue
        tokens = re.findall(r"\((\d+)(?:[-–](\d+))?\s+units?\)", line, re.I)
        require(tokens and len(tokens) == len(re.findall(r"(?<![a-z])units?\b", line, re.I)),
                "unexpected unit syntax")
        choice = bool(re.search(r"\bor\b", line, re.I))
        require(len(tokens) == 1 or (choice and len(set(tokens)) == 1 and len(tokens) == 2),
                "ambiguous combined line")
        alternatives += int(choice)
        a, b = tokens[0]
        lo, hi = int(a), int(b or a)
        require(0 < lo <= hi, "invalid unit interval")
        groups[lo, hi] += 1
    require(groups, "no unit-bearing rows")
    return {"unit_groups": [[lo, hi, n] for (lo, hi), n in sorted(groups.items())],
            "alternatives": alternatives, "footnotes": footnotes}


def read_plan(page, known):
    require(page["title"] == known["title"], "wrong degree title")
    # Student work galleries can repeat. Only the two academic selectors need to be unique.
    heading = "curriculum-head" if known["degree"] == "BSA+IT" else "sample-curriculum-head"
    items = [b for b in page["blocks"].values() if b["name"] in {heading, "curriculum-track"}]
    blocks = {block["name"]: block for block in items}
    require(len(blocks) == len(items) == 2, "ambiguous curriculum component")
    head = blocks[heading]
    track = blocks["curriculum-track"]
    require(head["order"] < track["order"] and "2026-2027 Academic Year" in norm(head["content"]["richText"]),
            "unverified program year")
    body = track["content"]
    require(body["title"] == str(known["degree_units"]) + "-UNIT SAMPLE CURRICULUM" and
            len(body["rows"]) == len(known["terms"]), "unexpected plan size")
    observed = []
    for position, item in enumerate(body["rows"]):
        y, sem = divmod(position, 2)
        expected = f"YEAR {WORDS[y]}, SEMESTER {WORDS[sem]}"
        match = re.fullmatch(re.escape(expected) + r" \(TOTAL UNITS:\s*(\d+)\)", norm(item["title"]))
        require(match, "semester heading changed")
        row = dict(year=y+1, semester=sem+1, units=int(match[1]), **unit_groups(item["content"]))
        observed.append(row)
    return observed


def compare(stream, known):
    page, sha = usc.object_from_page(stream, slug=known["source"].rsplit("/", 1)[-1], title=known["title"])
    observed = read_plan(page, known)
    require(observed == known["terms"], "school term observations changed " + known["degree"])
    require(sha == known["page_object_sha256"], "school page object changed " + known["degree"])
    if known["program_id"] == usc.PID:
        from .fall import NUMBERS, page_numbers
        require(page_numbers(page) == NUMBERS, "printed architecture numbers changed")
        require(usc.extract(page) == usc.verify(), "USC number or credit split changed")
    return sha


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--degree", choices=IDENTITIES)
    source = cli.add_mutually_exclusive_group()
    source.add_argument("--html", type=Path, help="compare one local HTML response for --degree")
    source.add_argument("--online", action="store_true", help="read each selected public program page once")
    args = cli.parse_args()
    if args.html and not args.degree:
        cli.error("--html requires --degree")
    rows = [p for p in verify() if args.degree is None or p["degree"] == args.degree]
    if args.html:
        with args.html.open("rb") as f:
            print(compare(f, rows[0]))
    elif args.online:
        for plan in rows:
            found = usc.read_public_page(plan["source"], lambda stream: compare(stream, plan))
            print(plan["degree"], found)
    else:
        print(packed(summary(rows)))


if __name__ == "__main__":
    main()
