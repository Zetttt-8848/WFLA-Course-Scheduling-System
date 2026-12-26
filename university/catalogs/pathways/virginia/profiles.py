"""Undergraduate department pages, observed credit counts and non-binding course references."""
from __future__ import annotations

import re

from ...plans.parse import text
from ...verify import require
from .locators import RECORDS, URLS

SCHOOL = "virginia.edu"
CODE = re.compile(r"\b([A-Z]{2,8})[ -]?([1-8]\d{3})(?!\w)")
REJECT = {"CMNEB", "FALL", "JTERM", "SPRING", "SUMMER", "TERM", "OR", "EXCEPT", "BA", "ONE", "HIXX"}
SHARED = {"p60a", "p61a"}
TOTALS = {
    **{r: ("major", 30) for r in
       "p02a p05a p29a p34a p39a p39b p40a p41a p42a p43a p48a p50a p52a p53a p60a p61a "
       "p65a p71a p74a p75a p82a".split()},
    **{r: ("degree", 120) for r in "p26a p44a p46a p47a p64a p70a".split()},
    "p01a": ("major_min", 29), "p03a": ("major", 33), "p04a": ("major_plus_prereqs", 30),
    "p11a": ("major_min", 55), "p19a": ("major", 31), "p22a": ("major_min", 30),
    "p27a": ("major", 33), "p38a": ("major", 33), "p49a": ("major", 31), "p62a": ("major_min", 32),
    "p63a": ("major_plus_prereqs", 27), "p69a": ("major", 34),
    "p78a": ("major_plus_prereqs", 46), "p79a": ("major_min", 30)}
COHORT = {
    "p02a": ("fall 2026", "new_major_from_fall_2026"), "p02b": ("fall 2026", "comparison_at_fall_2026"),
    "p04a": ("August 1, 2024", "declared_since_2024-08-01"),
    "p78a": ("August 1, 2024", "declared_since_2024-08-01"),
    "p40a": ("beginning in Fall 2025", "beginning_fall_2025"),
    "p79a": ("as of Fall 2024", "starts_from_fall_2024")}
CAUTIONS = {
    "p11a": "mixed_course_offering_terms", "p13b": "see_2026_27_exclusions",
    "p26c": "check_core_elective_policy", "p41a": "placement_threshold_pages_differ",
    "p42a": "placement_threshold_pages_differ", "p44a": "not_accepting_applications",
    "p46a": "inconsistent_year3_terms", "p60a": "shared_language_options",
    "p61a": "shared_area_options", "p64a": "includes_multiple_entry_routes",
    "p66b": "applied_table_course_title_inconsistency", "p73a": "multiple_program_options"}


def body(raw):
    from lxml import html
    x = html.fromstring(raw.decode("utf-8"))
    for e in x.xpath('//aside|//svg|//header|//footer|//script|//nav|//form|//style'):
        if e.getparent() is not None:
            e.drop_tree()
    main, = x.xpath("//main")
    return main


def labels(raw):
    """Printed codes only, including prerequisites, examples and exclusions. No numeric continuations."""
    out = []
    for m in CODE.finditer(raw):
        tail = raw[m.end():m.end() + 20]
        if m[1] in REJECT or re.match(
                r"[\s\-–]+level\b|\s*(?:or above|and above|or higher|[–-]\s*\d{4})", tail, re.I):
            continue
        code = m[1] + " " + m[2]
        if code not in out:
            out.append(code)
    return out


def listed(v):
    # Do not assign the joint department's course list to either language separately.
    return len(v["labels"]) >= 2 and v["ref"] not in SHARED


def variant(ref, get):
    item = {"ref": ref, "url": URLS[ref], "labels": [], "credit_count": None, "cohort": None,
            "caution": CAUTIONS.get(ref), "locator": "main"}
    if URLS[ref].endswith(".pdf"):
        item["locator"] = "see_paths_page_1"
        return item
    raw = text(get(ref))
    require(len(raw) > 400, f"insufficient source {ref}")
    if ref in COHORT:
        match, item["cohort"] = COHORT[ref]
        require(match.lower() in raw.lower(), f"date {ref}")
    if ref in TOTALS:
        domain, n = TOTALS[ref]
        token = "thirty" if ref == "p71a" else str(n)
        require(re.search(r"\b" + token + r"\)? (?:total )?credits?\b", raw, re.I), f"credit {ref}")
        item["credit_count"] = {"amount": n, "scope": domain}
    if ref == "p44a":
        require("not currently accepting applications" in raw, "check BPHM admissions")
    if ref == "p11a":
        raw = raw.split("Course Offerings")[0]
        item["locator"] = "main_before_course_offerings"
    item["labels"] = labels(raw)
    return item


def page(p, get):
    return {**{k: p[k] for k in ("school_id", "program_id", "unit_ids", "name", "degree")},
            "variants": [variant(ref, get) for ref in RECORDS[p["name"]]]}
