"""Course-term summaries from the Berkeley Senate report. Never count requests as people."""

from __future__ import annotations

from collections import Counter
from pathlib import Path

from ...campus.protocol import digest
from ..registry import _decoded
from .extract import AREAS, BLOCKS, PDF_DIGEST, TERMS, URL, decode, require

HERE = Path(__file__).resolve().parent
REPORT = HERE / "derived.json"
AUDITED = "efcd19982a36c0048bd04529696d52e85ff34073b7781397bf3eae9e7c31ff2b"
QUANTITIES = ("enrolled", "limit", "waitlisted", "rejected")
# Short labels preserve separate units even where two names both mention Social Sciences.
UNITS = {
    "Clg of Chemistry": "Chemistry",
    "Clg of Comp Data Sci & Soc": "Computing, Data Science and Society",
    "Clg of Engineering": "Engineering",
    "Clg of Environmental Design": "Environmental Design",
    "FPF-Social Sciences Div": "FPF Social Sciences",
    "Goldman School Public Policy": "Goldman Public Policy",
    "Haas School of Business": "Haas Business",
    "L&S Arts & Humanities Division": "Letters and Science, Arts and Humanities",
    "L&S Biological Sciences Div": "Letters and Science, Biological Sciences",
    "L&S Math & Phys Sciences Div": "Letters and Science, Mathematics and Physical Sciences",
    "L&S Social Sciences Division": "Letters and Science, Social Sciences",
    "L&S Undergrad Studies Division": "Letters and Science, Undergraduate Studies",
    "Rausser Clg Natural Resources": "Rausser Natural Resources",
    "School of Information": "Information",
    "School of Law": "Law",
    "School of Public Health": "Public Health",
}


def union_bounds(counts, *, max_classes_per_course=None):
    """Possible distinct people contributing to **these rejections** within one term only.

    One person contributes at most once per class. Without a class count, a course
    sum can include that person repeatedly. The interval is deliberately agnostic
    about other courses, accepted alternatives and applicant academic standing.
    """
    if not counts:
        return None
    require(all(type(n) is int and n >= 0 for n in counts), "Invalid reported count")
    if max_classes_per_course is None:
        lower = int(any(counts))
    else:
        m = max_classes_per_course
        require(type(m) is int and m > 0, "A positive class bound is required")
        lower = max((r + m - 1) // m for r in counts)
    return [lower, sum(counts)]


def matches(r, *, include_queue=True):
    """Allow rounding to the nearest displayed percentage point, including either tie."""
    numerator = r["enrolled"] + (r["waitlisted"] if include_queue else 0)
    return 2 * abs(100 * numerator - r["shown_pct"] * r["limit"]) <= r["limit"]


def statistics(rows):
    require(rows and len({r["term"] for r in rows}) == 1, "Keep terms separate")
    rejects = [r["rejected"] for r in rows]
    silent = [r for r in rows if r["waitlisted"] == 0 and r["rejected"] > 0]
    slack = [r for r in silent if r["enrolled"] < r["limit"]]
    largest = max(rows, key=lambda r: r["rejected"])
    return dict(
        course_terms=len(rows), **{k: sum(r[k] for r in rows) for k in QUANTITIES},
        rows_with_rejections=sum(v > 0 for v in rejects),
        rows_over_limit=sum(r["enrolled"] > r["limit"] for r in rows),
        rows_below_limit_with_queue=sum(r["enrolled"] < r["limit"] and r["waitlisted"] > 0 for r in rows),
        rows_zero_queue_with_rejections=len(silent),
        rejected_on_zero_queue_rows=sum(r["rejected"] for r in silent),
        rows_below_limit_zero_queue_with_rejections=len(slack),
        rejected_on_below_limit_zero_queue_rows=sum(r["rejected"] for r in slack),
        fits_fullness_with_queue=sum(matches(r) for r in rows),
        fits_enrollment_alone=sum(matches(r, include_queue=False) for r in rows),
        largest_rejection_row={"page": largest["page"], "row": largest["row"]},
        people_among_reported_rejections=union_bounds(rejects),
        if_each_row_deduplicated_by_person=union_bounds(rejects, max_classes_per_course=1),
    )


def _division_check(main, block, term, field):
    """Cross-foot course counts by division. Combine small groups only for display of sums."""
    limited = [x for x in main if x["term"] == term]
    reporting = {r["division"]: r[field] for r in block}
    by_unit = Counter(r["division"] for r in limited)
    require(set(reporting) <= set(UNITS) and set(by_unit) <= set(UNITS), "Unknown academic unit")
    counts, totals, pool = [], [], []
    for name, label in UNITS.items():
        size = by_unit[name]
        counts.append(dict(unit=label, appendix=size, summary=reporting.get(name)))
        if size < 3:
            if size:
                pool.extend(r for r in limited if r["division"] == name)
            continue
        members = [x for x in limited if x["division"] == name]
        totals.append({"unit": label, "rows": size, **{k: sum(r[k] for r in members) for k in QUANTITIES}})
    if pool:
        totals.append({"unit": "Units with one or two listed courses", "rows": len(pool),
                       **{k: sum(r[k] for r in pool) for k in QUANTITIES}})
    return dict(summary_rows=sum(reporting.values()), appendix_rows=sum(by_unit.values()),
                counts=counts, sums=totals)


def _term(tables, term, field):
    def selected(area):
        return [r for r in tables[area] if r["term"] == term]
    main = selected("appendix")
    base = {r["course"]: r for r in main}
    union, repeat = base.copy(), {}
    for area in ("stem", "composition", "cultures", "language"):
        other = selected(area)
        linked = [r for r in other if r["course"] in base]
        require(all(r[k] == base[r["course"]][k] for r in linked for k in QUANTITIES),
                "Repeated table contains conflicting counts. Do not silently pick a value.")
        repeat[area] = {
            "rows": len(other), "also_in_appendix": len(linked),
            "different_displayed_pct": sum(r["shown_pct"] != base[r["course"]]["shown_pct"] for r in linked),
        }
        require(area == "stem" or len(linked) == len(other), "Unexpected non-STEM topical addition")
        for r in other:
            union.setdefault(r["course"], r)
    # The appended course list is retained as printed, including below-cutoff rows.
    exceptions = [dict(page=r["page"], row=r["row"], limit=r["limit"])
                  for r in main if r["limit"] < 15]
    return dict(
        term=term, evidence_type="real_partial", status="reference_only",
        N=None, K=None, hard_violations=None, pass_95=None,
        distinct_undergraduate_requesters=None, class_overlap_table=None,
        appendix=statistics(main), stem=statistics(selected("stem")),
        union_of_printed_tables=statistics(list(union.values())), cross_table=repeat,
        division=_division_check(main, tables["division"], term, field), below_minimum=exceptions,
        appendix_fails_fullness_threshold=sum(r["enrolled"] + r["waitlisted"] < r["limit"] for r in main),
    )


def summarize(records):
    """Generate only aggregate results and row locators. Do not reproduce the source tables."""
    require([(a, p, i) for p, _, a, _, count in BLOCKS for i in range(1, count + 1)]
            == [tuple(row[:3]) for row in records], "Incomplete or reordered appendix")
    tables = decode(records)
    by_term = [_term(tables, term, field) for term, field in zip(TERMS, ("fall", "spring"), strict=True)]
    physical = Counter(row[0] for row in records)
    main = tables["appendix"]
    names = [{r["course"] for r in main if r["term"] == t} for t in TERMS]
    require(len(set.union(*names)) == physical["appendix"], "Blank or repeated appendix course")
    require({r["division"] for r in main} == set(UNITS), "Coverage of academic units changed")
    return {
        "version": "berkeley-aepe-2025-1", "school_id": "berkeley.edu", "term_reviews": by_term,
        "source": {"url": URL, "sha256": PDF_DIGEST, "retrieved_utc": "2026-12-27T10:42:14+00:00",
                   "memo": "2025-07", "appendix": "2025-03", "reviewed_pages": [2, *range(5, 23)],
                   "definition_pages": [5, 10, 11], "review": "historical, selected undergraduate courses",
                   "redistribution_license_observed": False},
        "published_controls": {
            "summary_pages_2_and_5": {"2024-fall": 589, "2025-spring": 492},
            "screen_page_10": {"2024-fall": 579, "2025-spring": 477},
            "routine_by_term_pages_2_and_5": {"2024-fall": 172, "2025-spring": 104},
            "undergraduate_courses_2024_25": 2650, "impacted_any_term": 930, "routine_any_term": 245,
        },
        "extraction": {
            "physical_rows": dict(physical), "page_counts": {str(n): sum(row[1] == n for row in records)
                                                            for n in range(6, 23)},
            "field_digest": digest(records), "appendix_numeric_fields": len(main) * 5,
            "appendix_in_both_terms": len(set.intersection(*names)),
            "appendix_offered_labels": len(set.union(*names)),
            "course_labels_across_all_tables": len({r["course"] for a in AREAS if a != "division"
                                                      for r in tables[a]}),
        },
    }


def verify(report):
    """Check cross-footings without the PDF. Full independent replay uses the original PDF."""
    require(tuple(x["term"] for x in report["term_reviews"]) == TERMS, "Wrong terms")
    controls, layout = report["published_controls"], report["extraction"]
    all_rows, routine_rows = 0, 0
    for r in report["term_reviews"]:
        term, a, d = r["term"], r["appendix"], r["division"]
        require(r["evidence_type"] == "real_partial" and r["status"] == "reference_only" and
                all(r[k] is None for k in ("N", "K", "hard_violations", "pass_95",
                                           "distinct_undergraduate_requesters", "class_overlap_table")),
                "No individual demand or acceptance result")
        require(a["course_terms"] == d["appendix_rows"] == controls["routine_by_term_pages_2_and_5"][term],
                "Appendix count mismatch")
        require(a["fits_fullness_with_queue"] == a["course_terms"], "Unexpected printed percentage")
        require(sum(x["rows"] for x in d["sums"]) == sum(x["appendix"] for x in d["counts"]) == a["course_terms"],
                "Division row count mismatch")
        require(sum(x["summary"] for x in d["counts"] if x["summary"] is not None) == d["summary_rows"],
                "Published division summary mismatch")
        require(all(x["summary"] == x["appendix"] for x in d["counts"] if x["summary"] is not None),
                "Division disagreement")
        for k in QUANTITIES:
            require(sum(x[k] for x in d["sums"]) == a[k], f"Unbalanced division total for {k}")
        merged = r["union_of_printed_tables"]
        require(merged["course_terms"] == a["course_terms"] + sum(
            x["rows"] - x["also_in_appendix"] for x in r["cross_table"].values()), "Duplicate courses")
        for group in (a, r["stem"], merged):
            require(group["people_among_reported_rejections"] == [int(group["rejected"] > 0), group["rejected"]],
                    "Unwarranted person count")
        routine_rows += a["course_terms"]
        all_rows += merged["course_terms"]
    require(routine_rows - layout["appendix_in_both_terms"] == layout["appendix_offered_labels"]
            == controls["routine_any_term"], "Annual count mismatch")
    require(all_rows <= sum(layout["physical_rows"].values()) * 2, "Impossible row count")
    require(digest(report) == AUDITED, "Frozen demand observation changed")


def load():
    result = _decoded(REPORT)
    verify(result)
    return result


def progress_rows():
    r = load()
    for item in r["term_reviews"]:
        yield dict(school_id=r["school_id"], term=item["term"], scenario_id="historical_rejected_registrations",
                   run_id=r["version"], evidence_type=item["evidence_type"], status=item["status"],
                   coverage={k: item["appendix"][k] for k in ("course_terms", "enrolled", "waitlisted",
                                                              "rejected", "rows_zero_queue_with_rejections")},
                   blocker="selected_course_terms_no_requester_or_class_overlap_keys",
                   N=None, K=None, hard_violations=None, pass_95=None,
                   artifact_path="university/provenance/berkeley_demand/README.md")
