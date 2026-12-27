"""Follow the complete v14 remainder. Only the USC school page supports new credit."""
from __future__ import annotations

from collections import Counter
from copy import deepcopy
import csv
from functools import lru_cache
from urllib.parse import urlsplit

from ...model import digest, read_rows
from ...verify import require
from ..reach14 import coverage as baseline
from . import usc

REVIEW = usc.ROOT / "review.jsonl"
REMAINDER = baseline.SNAPSHOT.with_name("remaining.csv")
REVIEW_HASH = "5cd5df35e40d900d3cec181806d076700a6d13b0891b53d82d635b3e14516302"
PREVIOUS_HASH = "24ba5a8993bccfb4a6490fa8bd2de3715916716a7c6bbbb825022860571fcc72"
GAPS_HASH = "5767d63267f16861b31e3630e5270533791ea66c0034c4485bfdd0e0975755bd"
ARTIFACT = "university/catalogs/pathways/reach15/evidence.md"
VERSION = "program-source-review-15"
METRICS = baseline.METRICS
EVIDENCE, NAMED, SAMPLE, YEAR, FOUR = METRICS
PERIODS = baseline.editions.PERIODS


def source_rows():
    for path, expected in ((REVIEW, REVIEW_HASH), (REMAINDER, GAPS_HASH), (baseline.SNAPSHOT, PREVIOUS_HASH)):
        require(digest(path.read_text(encoding="utf-8").encode()) == expected, "frozen input changed " + path.name)
    with REMAINDER.open(encoding="utf-8", newline="") as f:
        gaps = list(csv.DictReader(f))
    prior = {r["program_id"]: r for r in gaps}
    checks = read_rows(REVIEW)
    require(len(gaps) == len(prior) == len(checks) == 10 and
            [r["program_id"] for r in checks] == list(prior), "incomplete previous remainder")
    return prior, checks


def metrics(facts):
    """Use the printed architecture numbers without assigning seasons or catalog suffixes."""
    terms = facts["terms"]
    require(facts["program_id"] == usc.PID and facts["source"] == usc.URL and facts["edition"] == "2026-27"
            and facts["authority"] == "USC Catalogue", "wrong program or authority")
    require(facts["core_examples"] == ["ARCH 104", "ARCH 108"], "two named core examples")
    require([(t["year"], t["semester"]) for t in terms] ==
            [(year, sem) for year in range(1, 5) for sem in (1, 2)], "ordinal semesters changed")
    require(tuple(t["example_number"] for t in terms) == usc.NUMBERS and all(
        t["course_url"].startswith("https://arch.usc.edu/courses/" + t["example_number"].lower() + "-")
        for t in terms), "course and semester mismatch")
    require(sum(t["units"] for t in terms) == facts["degree_units"] ==
            sum(facts[k] for k in ("core_and_major_electives", "general_education", "free_electives")) == 128
            and facts["optional_units"] == 131 and facts["school_elective_minimum"] == 9,
            "degree totals or alternate track changed")
    # The v14 comparison excludes ordinal-only terms. Preserve all eight in a
    # separate field, without translating first/second semester into fall/spring.
    return [EVIDENCE, NAMED]


def reconstruct():
    prior, checks = source_rows()
    facts = usc.verify()
    prior_index = baseline.editions.index()
    require(prior.keys() == {pid for pid, item in prior_index.items() if not item["references"]},
            "unreviewed or already linked program")
    rows = {}
    for check in checks:
        pid = check["program_id"]
        base = prior[pid]
        original = prior_index[pid]
        school = base["school_id"]
        require(check.keys() == {"program_id", "access", "status", "url", "section", "note", "finding"} and
                all(check.values()) and all(original[k] == base[k] for k in ("school_id", "name", "status")) and
                original["url"] == base["directory_url"], "review provenance")
        parsed = urlsplit(check["url"])
        require(parsed.scheme == "https" and parsed.hostname and (parsed.hostname == school or
                parsed.hostname.endswith("." + school)) and not any((parsed.username, parsed.password,
                parsed.port, parsed.query)) and not any(c in check["url"] for c in " <>\t\r\n|"),
                "institutional HTTPS link required")
        credited = pid == usc.PID
        refs = []
        if credited:
            require(check["status"] == "linked" and check["url"] == usc.URL and check["access"] == "page_object"
                    and original["name"] == "Architecture and Inventive Technologies (BS)"
                    and original["identity"] == "USC School of Architecture" and original["degree"] == "BS"
                    and original["source_id"] == "usc.edu/listing-3", "USC program identity changed")
            refs.append(dict(use="evidence", via="page_object", url=usc.URL, period="current", edition=facts["edition"],
                             codes=facts["core_examples"], ordinal_semesters=facts["terms"], metrics=metrics(facts),
                             basis="public_curriculum_json", phase="recheck", section=check["section"],
                             observation=check["finding"], page_object_sha256=usc.PAGE_OBJECT))
        else:
            require(check["status"] == base["status"] != "linked" and
                    check["access"] in {"index", "page_read"}, "unverified content promoted")
        rows[pid] = {**base, "url": base["directory_url"], "status": check["status"], "references": refs,
                     "periods": ["current"] if credited else [], "scope": "current" if credited else check["status"],
                     "finding": check["finding"], "review": deepcopy(check), "overlap": None}
    return rows


@lru_cache(maxsize=1)
def index():
    return reconstruct()


def support(school=None):
    for pid, row in index().items():
        if school is None or row["school_id"] == school:
            for ref in row["references"]:
                for metric in ref["metrics"]:
                    yield metric, pid, ref["url"]


def summary(rows):
    active = [r for row in rows.values() for r in row["references"]]
    return dict(reviewed=len(rows), reviewed_schools=len({r["school_id"] for r in rows.values()}),
                status=dict(sorted(Counter(r["status"] for r in rows.values()).items())),
                access=dict(sorted(Counter(r["review"]["access"] for r in rows.values()).items())),
                added={metric: sum(any(metric in ref["metrics"] for ref in row["references"])
                                   for row in rows.values()) for metric in METRICS},
                credited_references=len(active), credited_urls=len({r["url"] for r in active}),
                edition="2026-27", ordinal_semesters=sum(len(r["ordinal_semesters"]) for r in active),
                facts_sha256=usc.FACT_DIGEST, review_sha256=REVIEW_HASH)


def progress_rows():
    yield dict(school_id="usc.edu", term="2026-27", scenario_id="architecture_and_inventive_technologies",
               run_id=VERSION, evidence_type="real_partial", status="reference_only",
               blocker="school_sample_no_individual_demand_or_capacity",
               coverage=summary({usc.PID: index()[usc.PID]}), artifact_path=ARTIFACT)


def verify():
    rows = reconstruct()
    require(rows == index() and set(support()) == {(m, usc.PID, usc.URL) for m in (EVIDENCE, NAMED)},
            "stale or altered evidence")
    return rows
