"""Rebuild the public evidence from all four official archive indexes."""
from __future__ import annotations

import json

from ...campus.protocol import digest
from ..relocations.review import NONE, read, require
from ..request_supply import irvine
from . import independent, reserves, stats, validate
from .source import HERE, PAGES, capture
from .validate import ID, metadata, review

RELEASE = HERE / "snapshots.json"
PIN = "5b65034003d64f1e21a1f2ad74fd784b45992efe29683afc1950a446d4f1223e"


def assemble(folder):
    entries = []
    numbers = []
    for day in irvine.DATES:
        counts, rows = capture(day, folder)
        result = stats.summarize(counts, rows, day)
        validate.snapshot(result, irvine.load()["observations"][len(entries)])
        independent.relational(PAGES, rows, result)
        entries.append(result)
        numbers.append(rows)
    changes = [stats.transition(a, b) for a, b in zip(numbers[:-1], numbers[1:], strict=True)]
    return review(dict(**metadata(), archive=entries, changes=changes,
                       reservations=reserves.compare(numbers[2], numbers[3])))


def packed(data):
    return json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":"))+"\n"


def load():
    result = review(read(RELEASE))
    require(digest(result) == PIN, "The full-term observation changed")
    return result


def progress_rows():
    output = load()
    for obs in output["archive"]:
        totals = obs["total"]
        linked = obs["links"]["undergraduate"]
        yield dict(school_id=output["school_id"], term=output["term"],
                   scenario_id="all_directory_codes_"+obs["date"], run_id=ID,
                   evidence_type=output["evidence_type"], status=output["status"], **NONE,
                   coverage=dict(as_of=obs["date"], directory_entries=len(obs["by_page"]),
                                 all_codes=totals["codes"], undergraduate_codes=totals["ug"],
                                 enrolled_code_entries=totals["own"], request_entries=totals["requests"],
                                 below_own_enrollment=totals["below"],
                                 closed_undergraduate_links=linked["closed"],
                                 linked_max_conflicts=linked["declared_flags"].get("different_cap", 0),
                                 clock_or_location_tba=totals["tba_any"],
                                 previous_cse_subset_included=True),
                   blocker="no_complete_request_population_or_verified_seat_rights",
                   artifact_path="university/provenance/irvine_term/README.md")


def compare(folder, output):
    reconstructed = assemble(folder)
    if output:
        require(output.resolve() != RELEASE.resolve(), "Never replace the reference during replay")
        with output.open("x", encoding="utf8", newline="\n") as f:
            f.write(packed(reconstructed))
    require(reconstructed == load() and digest(reconstructed) == PIN,
            "The rebuilt record differs from the reviewed archive")
    return reconstructed
