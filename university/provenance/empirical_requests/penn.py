"""Annual and spring Penn Global Seminar counts with explicit comparison units."""

from __future__ import annotations

from collections import Counter
from decimal import Decimal
from itertools import chain, product
from pathlib import Path

from ...campus.protocol import digest
from ..relocations.review import NONE, read, require

HERE = Path(__file__).resolve().parent
CHECKSUM = "14487f870197685f367c60e2621caece51a9c801f7150a6a38ba3a6c20a86eec"


def grade_vectors(n, labels):
    """Exhaust all integer counts giving exactly the displayed decimal precision."""
    require(len(labels) == 4 and type(n) is int and n > 0, "Wrong grade structure")
    options = []
    for value in labels:
        rate = Decimal(value)
        units = 10 ** (-rate.as_tuple().exponent)
        h = int(rate * units)
        options.append([k for k in range(n + 1)
                        if (2*h - 1)*n <= 200*units*k < (2*h + 1)*n])
    counts = list(product(*options))
    return dict(all_sums=sorted(set(map(sum, counts))),
                valid=[v for v in counts if sum(v) == n])


def listings(y):
    if "listed" in y:
        return Counter(y["listed"])
    return Counter(chain.from_iterable(y["listed_by_travel_window"].values()))


def destinations(y):
    return {k: v for _, region in y["regional_subtotals"].values() for k, v in region.items()}


def validate(x):
    require(x["scope"] == "penn_global_seminars" and x["school_id"] == "upenn.edu"
            and x["status"] == "reference_only" and x["evidence_type"] == "real_partial"
            and set(x).isdisjoint(NONE), "Wrong campus or outcome")
    a, b, c = [x["years"][k] for k in ("2022-23", "2023-24", "2024-25")]
    require(a["applications"] is None and x["application_source"] == "2024-25"
            and b["participants"] - a["participants"] == 85, "Wrong baseline")
    require(not grade_vectors(a["participants"], a["standing_pct"])["valid"],
            "Unexpected repair of the printed standing percentages")
    require(len(grade_vectors(b["participants"], b["standing_pct"])["valid"]) == 1,
            "Wrong middle-year breakdown")
    region_counts = c["regional_subtotals"].values()
    require(all(sum(m.values()) == v for v, m in region_counts), "Regional discrepancy")
    require(sum(v for v, _ in region_counts) == sum(c["standing"]) == c["participants"]
            == sum(destinations(c).values()), "Participant totals disagree")
    require(set(destinations(c)) == set(listings(c)) and sum(listings(c).values()) == c["courses"],
            "Current archive and annual report disagree")
    require(c["listed_by_travel_window"]["spring_break_2025"].count(x["bicycle"]["destination"]) == 2,
            "A destination total must not be assigned to a single course")
    for key, pct in c["pct_growth_reported"].items():
        require((2*pct-1)*b[key] <= 200*(c[key] - b[key]) < (2*pct+1)*b[key],
                "Percentage change mismatch")
    require(digest(x) == CHECKSUM, "Review evidence before changing it")
    return x


def load():
    return validate(read(HERE / "penn.json"))


def derive(x):
    validate(x)
    out = {}
    for term, y in x["years"].items():
        names = listings(y)
        pub = y["printed_labels"] if "printed_labels" in y else destinations(y)
        r = dict(titles=sum(names.values()), places=len(names),
                 archive_only=sorted(set(names) - set(pub)), report_only=sorted(set(pub) - set(names)))
        if "standing_pct" in y:
            r["standing"] = grade_vectors(y["participants"], y["standing_pct"])
        if y["applications"] is not None:
            # Conditional only. No transfer of the undated rule to these academic years.
            bound = 2 * x["faq"]["applications_per_semester"]
            low = (y["applications"] + bound - 1) // bound
            r["applicants_if_two_terms"] = (low, y["applications"])
            r["minimum_outside_if_two_terms"] = max(0, low - y["participants"])
        out[term] = r
    bike = x["bicycle"]
    pair = destinations(x["years"]["2024-25"])[bike["destination"]]
    return dict(annual=out, gap=bike["applications"] - bike["places"],
                min_other_if_fixed=max(0, pair - bike["places"]), combined=pair)


def progress_rows():
    x = load()
    common = dict(school_id=x["school_id"], evidence_type=x["evidence_type"], status=x["status"],
                  run_id=x["schema"], artifact_path="university/provenance/empirical_requests/PENN.md",
                  **NONE)
    for year, y in x["years"].items():
        coverage = dict(courses_reported=y["courses"], program_participation=y["participants"],
                        archive_entries=sum(listings(y).values()), complete_bundles=False)
        if y["applications"] is not None:
            coverage["program_applications"] = y["applications"]
        yield dict(term="review-" + x["checked"], scenario_id="penn_global_" + year.replace("-", "_"),
                   coverage=coverage, blocker="annual_program_counts_without_linked_requests", **common)
    b = x["bicycle"]
    yield dict(term=b["term"], scenario_id="penn_bicycle_global_seminar",
               coverage=dict(applications=b["applications"], reported_places=b["places"],
                             course_assignments_observed=False),
               blocker="single_course_applications_without_decision_history_or_full_bundles", **common)
