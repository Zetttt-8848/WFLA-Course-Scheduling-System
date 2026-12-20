"""Supplement standard Rice checks with explicitly marked matriculant reservations."""
from __future__ import annotations

from argparse import ArgumentParser
from datetime import date
import json
from pathlib import Path
import re
from shutil import copyfile
from tempfile import TemporaryDirectory

from .rice import DETAIL, _read, _text
from .rice_cases import export, meetings as _base
from .rice_data import sections

DATA = Path(__file__).with_name("rice-reservations.json")
RESERVED = "Reserved Seats for Fall Semester 2026 Matriculants:"
COHORT = "Fall Semester 2026 Matriculants"


def _parse(page, code, ref):
    if code + " (CRN: " + ref + ")" not in {_text(t) for t in page.select("h2")}:
        raise ValueError("Unexpected CRN")
    fields = {_text(b): _text(b.parent).removeprefix(_text(b)).strip() for b in page.select("b")
              if _text(b) in {"Section Max Enrollment:", "Section Enrolled:", RESERVED,
                              "Enrollment data as of:"}}
    cap = fields["Section Max Enrollment:"]
    n = re.fullmatch(r"(\d+) \(Reserved \+ All Others\)", fields["Section Enrolled:"])
    reserve = re.fullmatch(r"(\d+) \(\d+ Available\)", fields[RESERVED])
    stamp = fields["Enrollment data as of:"]
    if (not n or not reserve or not cap.isdecimal() or int(reserve[1]) > int(cap)
            or not re.fullmatch(r"\d{1,2}-[A-Z]{3}-\d{4} \d{1,2}:\d\d[AP]M", stamp)):
        raise ValueError("Review published reservation labels")
    # No subgroup enrollment count or remaining availability is recorded.
    return int(n[1]), int(cap), int(reserve[1]), stamp


def build(cache, dest, version):
    if dest.exists():
        raise ValueError("Use a new destination")
    totals = json.loads((cache / "COMP-aggregate.json").read_text("utf8"))
    prior = {r["ref"] for r in totals["records"]}
    if totals["subject"] != "COMP" or len(prior) != totals["calls"] or len(prior) < 10:
        raise ValueError("Recheck the prior ordinary-format subtotal")
    target = {r["ref"]: r for r in sections() if r["subject"] == "COMP" and any(t[1] for t in r["slots"])}
    missing = set(target) - prior
    if prior - set(target) or not missing:
        raise ValueError("No separate reservation cases to reconcile")
    rows = {}
    for ref in sorted(missing):
        label = target[ref]["course"] + " " + target[ref]["section"]
        source, page = _read(DETAIL + ref)
        n, cap, reserved, stamp = _parse(page, label, ref)
        totals["records"].append(dict(ref=ref, source=source, section_max=cap,
                                      permission_required=False, as_of=stamp))
        totals["calls"] += 1
        totals["numerator"] += n
        totals["denominator"] += cap
        rows[ref] = dict(code=label, section_max=cap, reserved=reserved, cohort=COHORT,
                         as_of=stamp, source=source)
    if totals["calls"] != len(target):
        raise ValueError("Aggregate is incomplete")
    dest.mkdir(parents=True)
    with TemporaryDirectory(dir=dest) as tmp:
        merged = Path(tmp)
        for src in cache.glob("[0-9][0-9][0-9][0-9][0-9].json"):
            copyfile(src, merged / src.name)
        (merged / "COMP-aggregate.json").write_text(json.dumps(totals), "utf8")
        export(merged, "COMP", dest / "rice-cases", version)
    meta = dict(school_id="rice.edu", term="2026-fall", version=version,
                scope="Explicit reservation labels among timed COMP sections with annotated counts",
                records=rows)
    (dest / DATA.name).write_text(json.dumps(meta, indent=2) + "\n", "utf8", newline="\n")


def meetings():
    """Join explicit reservation evidence. Unknown for all other sections."""
    meta = json.loads(DATA.read_text("utf8"))
    if meta["school_id"] != "rice.edu" or meta["term"] != "2026-fall":
        raise ValueError("Unknown reservation scope")
    reserves = meta["records"]
    seen = set()
    for r in _base("COMP"):
        item = reserves.get(r["ref"])
        if item is not None:
            seen.add(r["ref"])
            if (item["code"] != r["course"] + " " + r["section"] or item["cohort"] != COHORT
                    or item["section_max"] != r["section_max"] or item["source"]["url"] != r["source"]
                    or item["as_of"] != r["as_of"] or not 0 <= item["reserved"] <= r["section_max"]):
                raise ValueError("Contradictory reservation evidence")
        yield dict(r, reserved=item["reserved"] if item else None, cohort=item["cohort"] if item else None)
    if seen != set(reserves):
        raise ValueError("Unresolved reservation identity")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path)
    parser.add_argument("--dest", type=Path)
    parser.add_argument("--version", type=date.fromisoformat)
    args = parser.parse_args()
    if any(vars(args).values()):
        if not all(vars(args).values()):
            parser.error("Provide cache, destination and version together")
        build(args.cache, args.dest, args.version.isoformat())
    else:
        print(json.dumps({r["ref"]: {"section_max": r["section_max"], "reserved": r["reserved"],
                                     "cohort": r["cohort"]}
                          for r in meetings() if r["reserved"] is not None}, indent=2))
