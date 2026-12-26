"""Reproducible fall semester comparison and concise witness tables."""

from __future__ import annotations

import argparse
from pathlib import Path

from ...model import BASE, digest, packed, read_json, read_rows, write_json, write_rows
from ...verify import require
from ..dornsife import records as charts
from ..records import seal
from .screen import GAPS, screen, summary

RELEASE = BASE / "pathways/dornsife_fall/data"
VERSION = "usc-dornsife-2026-fall-v1"
SEAL = "f5e27ce4d59fdf0c5accf0ac0ee730d07756b3a6b92ac1e1efe7521e5f7d1e07"


def signatures(payload):
    return {name: digest("".join(packed(r) + "\n" for r in rows).encode()) for name, rows in payload.items()}


def compact(payload):
    rows = []
    for r in payload["terms"]:
        rows.append({k: v for k, v in r.items() if k not in ("program_id", "chart")})
    labels = {}
    for r in payload["labels"]:
        key = (r["label"], r["units"])
        value = {k: v for k, v in r.items() if k not in ("id", "year", "program_id", "row", "entry", "included")}
        require(labels.setdefault(key, value) == value, "label result depends on row")
    return {"terms": rows, "panels": list(labels.values())}


def measurements(payload):
    return {"entry": summary(payload, True), "projection": summary(payload, False),
            "registration_verified": None, "modeled_students": None, "available_seats": None}


def export(folder):
    require(not folder.exists(), "choose a new directory")
    data = screen()
    small = compact(data)
    claims = measurements(data)
    folder.mkdir(parents=True)
    for name, rows in small.items():
        write_rows(folder / (name + ".jsonl"), rows)
    write_json(folder / "coverage.json", {
        "school_id": "usc.edu", "term": "2026-fall", "schema": VERSION,
        "chart_seal": charts.SEAL, "summary": claims, "replay": signatures(data), "files": seal(folder)})


def full_tables(folder):
    """Optional, unaggregated local export. Preserve unresolved and excluded rows."""
    require(not folder.exists() and not folder.resolve().is_relative_to(BASE.resolve()),
            "choose a new directory outside data")
    data = screen()
    require(signatures(data) == read_json(RELEASE / "coverage.json")["replay"], "inputs changed")
    folder.mkdir(parents=True)
    for name, rows in data.items():
        write_rows(folder / (name + ".jsonl"), rows)


def terms(folder=RELEASE):
    return read_rows(folder / "terms.jsonl")


def panels(folder=RELEASE):
    return read_rows(folder / "panels.jsonl")


def verify(folder=RELEASE, deep=False):
    require(digest((folder / "coverage.json").read_bytes().replace(b"\r\n", b"\n")) == SEAL, "new edition")
    report = read_json(folder / "coverage.json")
    require(report["files"] == seal(folder) and report["schema"] == VERSION, "digest mismatch")
    require(report["chart_seal"] == charts.SEAL, "new charts")
    charts.verify()
    paths = {p["id"]: p for p in charts.load_paths() if p["edition"] == charts.LATEST}
    rows = terms(folder)
    require(len(rows) == 4 * len(paths) and {(t["id"], t["year"]) for t in rows} ==
            {(k, y) for k in paths for y in range(1, 5)}, "coverage mismatch")
    for row in rows:
        p = paths[row["id"]]
        require(p["page"] == row["page"] and p["ref"] == row["ref"], "chart mismatch")
        require(row["closed"] + len(row["outside"]) == row["row_count"], "cell count")
        for g in GAPS:
            d = row[f"gap{g}"]
            require((d["status"] == "weekly_witness") == bool(d["witness"]), "witness missing")
            require((d["status"] == "no_weekly_combination") == bool(d["conflict"]), "conflict missing")
            if d["witness"]:
                require(d["counts"].keys() == d["witness"].keys(), "missing assignment")
                used = [n for course, sections in d["witness"].values() for n in sections]
                require(len(used) == len(set(used)), "section reused")
    if deep:
        data = screen()
        require(signatures(data) == report["replay"] and measurements(data) == report["summary"],
                "full replay mismatch")
        require(compact(data) == {"terms": rows, "panels": panels(folder)}, "row replay mismatch")
    return report["summary"]


def progress_rows():
    yield {"school_id": "usc.edu", "term": "2026-fall", "scenario_id": "usc_dornsife_fall",
           "run_id": VERSION, "evidence_type": "real_partial", "status": "reference_only",
           "coverage": read_json(RELEASE / "coverage.json")["summary"],
           "blocker": "partial_week_projection_no_enrollment_or_eligibility",
           "artifact_path": "university/catalogs/pathways/dornsife_fall/data/coverage.json"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--export", type=Path)
    parser.add_argument("--deep", action="store_true")
    args = parser.parse_args()
    if args.out:
        export(args.out)
    if args.export:
        full_tables(args.export)
    print(packed(verify(args.out or RELEASE, args.deep)))
