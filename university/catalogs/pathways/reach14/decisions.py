"""Separate retrieved program text from search leads and recorded rejections."""
from __future__ import annotations

from collections import Counter
from copy import deepcopy
import csv
from functools import lru_cache
from urllib.parse import urldefrag

from ...model import BASE, digest, packed, read_json, read_rows
from ...verify import require
from ..georgetown import records as bulletin
from ..reach13 import coverage as baseline
from . import cohort, review

RECHECKS = cohort.ROOT / "rechecks.jsonl"
ARTIFACT = "university/catalogs/pathways/reach14/evidence.md"
VERSION = "program-source-review-14"
SEAL = "6afdbe7f47f0cca95c1542067e4186db5b3d3219dc2633c0ed63ea3ed52b2f22"
METRICS = baseline.METRICS
EVIDENCE, NAMED, SAMPLE, YEAR, FOUR = METRICS
PERIODS = review.PERIODS
DIRECT = {"reader", "page"}
METHODS = {"emory.edu": "degree_history", "georgetown.edu": "archived_bulletin", "illinois.edu": "official_revision",
           "umich.edu": "academic_page", "usc.edu": "public_curriculum_json"}


def seal():
    """Hash text with normalized line endings, including findings and excluded observations."""
    files = [cohort.FILE, *sorted(review.FOLDER.glob("*.jsonl")), RECHECKS]
    require({f.stem + ".edu" for f in files[1:-1]} == cohort.GAPS.keys(), "unexpected school files")
    items = {f.relative_to(cohort.ROOT).as_posix(): digest(f.read_text(encoding="utf-8").encode())
             for f in files}
    return digest(packed(items).encode())


def georgetown(checks):
    """Tie two admissions headings to one examined BSBA bulletin, without duplicating courses."""
    cases = {v["program_id"]: v["references"][0] for v in checks
             if v["method"] == "archived_bulletin"}
    require(len(cases) == 2 and len({r["url"] for r in cases.values()}) == 1, "BSBA shared source")
    url = next(iter(cases.values()))["url"]
    base = bulletin.RELEASE
    source, = [r for r in read_rows(base / "sources.jsonl") if r["url"] == url]
    page, = [r for r in read_rows(base / "pages.jsonl") if r["url"] == url]
    require(all(r["sha256"] == source["sha256"] and r["edition"] == "2026-27" for r in cases.values())
            and source["accessed"] == "2026-12-20", "BSBA archive changed")
    require(page["name"] == "International Business Regional Studies, BSBA" and page["program_id"] is None
            and not page["campus_conflict"] and not page["degree_conflict"], "BSBA page mismatch")
    table, = [r for r in read_rows(base / "tables.jsonl") if r["id"] == page["tables"][0]]
    require(bulletin.table_id(bulletin.course_content(table)) == table["id"], "BSBA table content")
    programs = {r["program_id"]: r for r in read_rows(BASE / "programs/georgetown.edu.jsonl")
                if r["program_id"] in cases}
    require({r["name"] for r in programs.values()} == {"International Business", "Regional Studies"}
            and all(r["degree"] == "BSBA" and r["locator"] == page["school_label"] + " / " + r["name"]
                    for r in programs.values()), "BSBA admissions headings")
    for pid, program in programs.items():
        wanted = [r[3][0] for r in table["rows"][:2]] if program["name"] == "Regional Studies" else []
        require(cases[pid].get("codes", []) == wanted, "BSBA subprogram course scope")


def material():
    """Read the immutable first pass and explicit follow-ups separately, never by name alone."""
    require(seal() == SEAL, "review inputs changed")
    original = review.read()
    with cohort.FILE.open(encoding="utf-8", newline="") as f:
        directory = {row["program_id"]: row for row in csv.DictReader(f)}
    require(directory.keys() == original.keys() and len(directory) == 115, "review population")
    checks = read_rows(RECHECKS)
    extra = {}
    prior = {s["school_id"]: s for s in read_json(baseline.SNAPSHOT)["schools"]}
    for c in checks:
        require(c.keys() == {"program_id", "checked", "method", "conclusion", "references"},
                "unexpected confirmation fields")
        pid = c["program_id"]
        require(pid in original and pid not in extra, "unmatched or repeated follow-up")
        school = directory[pid]["school_id"]
        require(c["method"] == METHODS.get(school) and c["checked"] == review.REVIEWED
                and c["conclusion"].strip(), "confirmation metadata")
        refs = c["references"]
        require(len({r["url"] for r in refs}) == len(refs) and
                any(r["use"] == "evidence" and r["via"] in DIRECT for r in refs), "unconfirmed follow-up")
        for ref in refs:
            review.validate_reference(ref, school, prior[school])
        extra[pid] = c
    georgetown(checks)
    return directory, original, extra


def eligible(ref):
    """Inherit v13's rule that a future proposal can support a link only."""
    if ref["via"] not in DIRECT or ref["use"] != "evidence":
        return ()
    if ref["period"] == "future":
        return (EVIDENCE,)
    return review.metrics(ref)


def classify(periods, decision):
    periods = set(periods)
    if not periods:
        return "index_only" if decision == "linked" else decision
    if "future" in periods:
        require(periods == {"future"}, "future and existing pathways mixed")
    if "current" in periods:
        return "current"
    if len(periods) == 1:
        return next(iter(periods)) + "_only"
    return "_".join(p for p in PERIODS if p in periods)


def reconstruct():
    directory, original, extra = material()
    result = {}
    for pid, raw in original.items():
        follow = extra.get(pid)
        refs = []
        for phase, reference_list in (("review", raw["references"]),
                                      ("recheck", follow["references"] if follow else [])):
            for ref in reference_list:
                refs.append({**ref, "phase": phase, "metrics": list(eligible(ref)),
                             "basis": follow["method"] if phase == "recheck" else "program_review"})
        active = [r for r in refs if r["metrics"]]
        require(len({r["url"] for r in active}) == len(active), "duplicated credited source")
        periods = [p for p in PERIODS if any(r["period"] == p for r in active)]
        scope = classify(periods, raw["decision"])
        result[pid] = {**directory[pid], "name": raw["name"], "scope": scope, "periods": periods,
                       "status": "linked" if active else scope, "references": active, "observations": refs,
                       "initial": raw["finding"], "finding": follow["conclusion"] if follow else raw["finding"],
                       "overlap": raw.get("overlap")}
    return result


@lru_cache(maxsize=1)
def index():
    return reconstruct()


def claims(rows):
    return {(metric, pid, ref["url"]) for pid, item in rows.items()
            for ref in item["references"] for metric in ref["metrics"]}


def support(school=None):
    for pid, entry in index().items():
        if school is None or entry["school_id"] == school:
            for ref in entry["references"]:
                for metric in ref["metrics"]:
                    yield metric, pid, ref["url"]


def summary(rows):
    entries = list(rows.values())
    obs = [r for row in entries for r in row["observations"]]
    active = [r for r in obs if r["metrics"]]
    def count(period=None):
        return {key: len({pid for pid, item in rows.items() for ref in item["references"]
                          if (period is None or ref["period"] == period) and key in ref["metrics"]})
                for key in METRICS}
    return {"reviewed": len(rows), "reviewed_schools": len({row["school_id"] for row in entries}),
            "status": dict(sorted(Counter(e["status"] for e in entries).items())),
            "period_sets": dict(sorted(Counter("+".join(e["periods"]) or "none" for e in entries).items())),
            "added": count(), "by_period": {p: count(p) for p in PERIODS},
            "observations": len(obs), "rechecks": sum(x["phase"] == "recheck" for x in obs),
            "urls": len({r["url"] for r in obs}), "documents": len({urldefrag(r["url"]).url for r in obs}),
            "credited_references": len(active), "credited_urls": len({r["url"] for r in active}),
            "access_modes": dict(sorted(Counter(r["via"] for r in obs).items())),
            "source_claims": len(claims(rows)), "pinned_inputs": SEAL}


def progress_rows():
    """Only schools with credited additions receive a new provenance layer."""
    rows = index()
    for school in sorted({r["school_id"] for r in rows.values() if r["references"]}):
        subset = {k: v for k, v in rows.items() if v["school_id"] == school}
        yield {"school_id": school, "term": "mixed_editions", "scenario_id": "previous_unlinked_programs",
               "run_id": VERSION, "evidence_type": "real_partial", "status": "reference_only",
               "blocker": "partial_evidence_no_individual_demand_or_capacity",
               "coverage": summary(subset), "artifact_path": ARTIFACT}


def verify():
    rows = reconstruct()
    require(rows == index() and claims(rows) == set(support()), "stale or altered release index")
    return deepcopy(rows)
