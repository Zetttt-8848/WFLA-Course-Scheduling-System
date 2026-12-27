"""Join source notes to the project cohort. Do not infer a student denominator."""

from __future__ import annotations

from collections import Counter
from datetime import date
from pathlib import Path
import re

from ...baseline.replay import population
from ...campus.protocol import digest
from .. import atlas
from ..registry import DAY, _decoded, allowed_url

HERE = Path(__file__).resolve().parent
FROZEN = "61a6a0bac38fd8078f72a66a553531dbe564633c8be88adcd10128ebe160df89"
SCHEMA = "registration-signals-1"
LABELS = {
    "reported_rejections": "Rejection counts",
    "reported_rates": "Placement and offer rates",
    "ranked_requests": "Ranked choices",
    "batch_allocation": "Batch allocation",
    "approval": "Permission",
    "no_queue": "No list in this process",
    "partial_queue": "Selective or optional list",
    "queue_transition": "Movement on a list",
    "administrative": "Staff reporting",
}
METHODS = {"official_page": "Page", "official_pdf": "PDF", "indexed_excerpt": "Excerpt"}
OUTCOMES = {"reported_rates", "reported_rejections"}
FIELDS = {"title", "url", "method", "checked", "dated", "terms", "scope",
          "stage", "locator", "evidence", "missing"}


def inspect_sources(data):
    schools = population()
    if set(data) != {s["domain"] for s in schools}:
        raise ValueError("Source keys differ from the ranked project cohort")
    links = set()
    for school in schools:
        key = school["domain"]
        source = data[key]
        if not isinstance(source, dict) or set(source) != FIELDS:
            raise ValueError(f"{key} has missing or unreviewed fields")
        for field in FIELDS - {"dated", "terms"}:
            s = source[field]
            if (not isinstance(s, str) or not s.strip() or s.strip() != s
                    or s.startswith(("=", "+", "-", "@")) or any(ord(c) < 32 or c in "|[]<>" for c in s)):
                raise ValueError(f"{key} malformed {field}")
        url = source["url"]
        if not allowed_url(key, url) or url in links:
            raise ValueError(f"{key} duplicate or unexpected URL")
        links.add(url)
        method, stage = source["method"], source["stage"]
        if (method not in METHODS or stage not in LABELS or source["checked"] != DAY
                or (method == "official_pdf" and not url.lower().endswith(".pdf"))):
            raise ValueError(f"{key} unexpected source classification")
        stamp = source["dated"]
        if stamp is not None and (not isinstance(stamp, str)
                                  or date.fromisoformat(stamp).isoformat() != stamp or stamp > DAY):
            raise ValueError(f"{key} invalid publication or update date")
        terms = source["terms"]
        if terms is not None:
            if (not isinstance(terms, list) or not terms
                    or any(not isinstance(t, str) or not re.fullmatch(r"\d{4}-(fall|autumn|spring)", t)
                           for t in terms) or sorted(set(terms)) != terms):
                raise ValueError(f"{key} invalid term scope")
        if stage in OUTCOMES and (terms is None or method == "indexed_excerpt"):
            raise ValueError(f"{key} outcomes require a dated period and direct evidence")
    if digest(data) != FROZEN:
        raise ValueError("Source notes changed. Recheck the source, period, unit and scope.")
    return schools


def rows(data):
    for school in inspect_sources(data):
        key = school["domain"]
        source = data[key]
        yield dict(school_id=key, school=school["en"], cn=school["cn"],
                   source_id="src-" + digest([key, source["url"]])[:14], **source,
                   N=None, K=None, hard_violations=None, pass_95=None)


def build():
    entries = list(rows(_decoded(HERE / "sources.json")))
    prior = atlas.build()
    atlas.verify(prior)
    prior_links = {ref["url"]: ref["source_id"] for ref in prior["sources"]}
    for r in entries:
        r["also_in_atlas"] = r["url"] in prior_links
        if r["also_in_atlas"] and prior_links[r["url"]] != r["source_id"]:
            raise ValueError("Institution mismatch on the same URL")
    known_refs = {r["source_id"] for r in entries} | set(prior_links.values())
    links = {r["url"] for r in entries} | set(prior_links)
    if len(known_refs) != len(links):
        raise ValueError("Source key collision")
    return dict(schema=SCHEMA, checked=DAY, status="reference_only", evidence_type="real_partial",
                source_digest=FROZEN, rows=entries,
                methods=dict(Counter(r["method"] for r in entries)),
                stages=dict(Counter(r["stage"] for r in entries)),
                outcome_sources=sum(r["stage"] in OUTCOMES for r in entries),
                atlas_overlap=sum(r["also_in_atlas"] for r in entries),
                distinct_urls_with_atlas=len(links))


def progress_rows():
    """Optional ledger rows describe the review itself, separate from any term measurements."""
    for r in rows(_decoded(HERE / "sources.json")):
        yield dict(school_id=r["school_id"], term="review-" + DAY, scenario_id="registration_observability",
                   run_id=SCHEMA, evidence_type="real_partial", status="reference_only",
                   coverage={k: r[k] for k in ("source_id", "method", "terms", "scope", "stage")},
                   blocker="no_linked_request_and_outcome_census",
                   artifact_path="university/provenance/registration_signals/README.md",
                   N=None, K=None, hard_violations=None, pass_95=None, student_load_p95=None,
                   instructor_load_p95=None, affected=None, recovered=None, newly_unserved=None,
                   runtime_s=None)
