"""Recount credited ID/URL/metric triples from the signed inputs without using the join code.

The second computation checks internal consistency. It does not query university systems,
confirm current page availability or establish that a student followed any sample pathway.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path
from urllib.parse import urlsplit

from ...verify import require

ROOT = Path(__file__).parent
METRICS = ("evidence", "named_list", "sample", "sample_with_year_code", "sample_with_four_year_codes")


def _objects(source):
    with source.open(encoding="utf-8") as stream:
        for line in stream:
            yield json.loads(line)


def recount():
    with (ROOT / "cohort.csv").open(encoding="utf-8", newline="") as stream:
        population = list(csv.DictReader(stream))
    expected = {r["program_id"]: r for r in population}
    require(len(expected) == len(population) == 115, "audit population")
    seen = set()
    triples = set()
    for path in [*sorted((ROOT / "reviews").glob("*.jsonl")), ROOT / "rechecks.jsonl"]:
        for item in _objects(path):
            pid = item["program_id"]
            require(pid in expected, "audit unexpected ID")
            school = expected[pid]["school_id"]
            if path.name == "rechecks.jsonl":
                require(pid in seen, "follow-up without review")
            else:
                require(path.stem + ".edu" == school and item["name"] == expected[pid]["name"]
                        and pid not in seen, "audit ID, name or school")
                seen.add(pid)
            for src in item["references"]:
                if src["use"] != "evidence" or src["via"] in {"http_404", "index"}:
                    continue
                url = src["url"]
                host = urlsplit(url)
                require(src["via"] in {"page", "reader"} and host.scheme == "https" and
                        (host.netloc == school or host.netloc.endswith("." + school)), "audit source")
                link = ("evidence", pid, url)
                require(link not in triples, "double credit")
                triples.add(link)
                if src["period"] == "future":
                    continue
                codes = set(src.get("codes", []))
                if len(codes) >= 2:
                    triples.add(("named_list", pid, url))
                cells = src.get("sample", [])
                if not cells:
                    continue
                labels = {(y, term) for y, term, code in cells if code in codes}
                require(len(labels) == len(cells) >= 2, "audit incomplete term labels")
                triples.update({("sample", pid, url), ("sample_with_year_code", pid, url)})
                if all(any(n == year for n, _ in labels) for year in range(1, 5)):
                    triples.add(("sample_with_four_year_codes", pid, url))
    require(expected.keys() == seen, "audit missing reviews")
    return triples


def reconcile(before, after, triples):
    """Compute every per-school delta from separately deduplicated program IDs."""
    by_school = {s["school_id"]: s for s in before["schools"]}
    require(len(by_school) == len(after["schools"]) == 41 and
            list(by_school) == [s["school_id"] for s in after["schools"]], "audit school set or order")
    added = {metric: {p for m, p, _ in triples if m == metric} for metric in METRICS}
    require(added["sample_with_four_year_codes"] <= added["sample_with_year_code"] <= added["sample"]
            <= added["named_list"] <= added["evidence"], "audit invalid new metric nesting")
    require(added["evidence"] == {p for _, p, _ in triples}, "audit missing evidence")
    for now in after["schools"]:
        school = now["school_id"]
        old = by_school[school]
        for k in old.keys() - {"counts", "layers", "supplements"}:
            require(now[k] == old[k], "audit changed school population or validation status")
        for metric in METRICS:
            n = old["counts"][metric]
            delta = sum(pid.startswith(school + "/p/") for pid in added[metric])
            expected = None if n is None else n + delta
            require((n is not None or not delta) and now["counts"][metric] == expected,
                    "audit unsupported metric or wrong count")
        counts = now["counts"]
        require(counts["no_link_in_scope"] == now["primary"] - counts["evidence"] and
                counts["evidence_without_sample"] == counts["evidence"] - (counts["sample"] or 0),
                "audit sample balance")
        if counts["evidence"] == old["counts"]["evidence"]:
            require(now == old, "audit unrelated school changed")
        else:
            require(now["layers"] == old["layers"] + ["reach14"] and
                    now["supplements"][:-1] == old["supplements"] and
                    now["supplements"][-1]["artifact"].endswith("/reach14/evidence.md"),
                    "audit lineage")
    for metric in METRICS:
        expected = before["summary"][metric]["program_ids"] + len(added[metric])
        require(after["summary"][metric]["program_ids"] == expected, "audit aggregate disagreement")
    require(after["directory"]["primary"] == before["directory"]["primary"] == 4332 and
            after["directory"]["no_link_in_scope"] + len(added["evidence"]) == 115,
            "audit fixed denominator")
    return len(triples)
