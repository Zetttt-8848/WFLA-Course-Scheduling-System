"""CDS I3 interval checks. No capacities or undergraduate-only enrollments inferred."""
from __future__ import annotations

from ..common import check

BANDS = ["2-9", "10-19", "20-29", "30-39", "40-49", "50-99", "100+", "Total"]
TYPES = ["sections", "subsections"]
LOW = [2, 10, 20, 30, 40, 50, 100]
HIGH = [9, 19, 29, 39, 49, 99]
SCOPE = {
    "bands": BANDS,
    "counts": "Fall CDS I3 class sections and separately scheduled subsections, reported separately.",
    "minimum": "Lower bound of all enrollments across the displayed size bands, not undergraduate-only.",
    "maximum": "No finite band-derived upper bound if the 100+ group is positive.",
    "missing": "Unreported, not separately legible or excluded. Do not impute as 0.",
}


def analyze(values):
    check(len(values) == len(BANDS) and all(v is None or type(v) is int and v >= 0 for v in values),
          "Invalid section count")
    reported = values[-1]
    seen = [n for n in values[:-1] if n is not None]
    complete = len(seen) == len(LOW)
    if complete and reported is not None:
        check(sum(seen) == reported, "Class-size bands do not reconcile")
    elif reported is not None:
        check(sum(seen) <= reported, "Visible counts exceed reported total")
    counts = values[:-1]
    known = complete and reported is not None
    lo = sum(n * a for n, a in zip(counts, LOW, strict=True)) if known else None
    hi = sum(n * b for n, b in zip(counts[:-1], HIGH, strict=True)) if known and counts[-1] == 0 else None
    return {"reported_total": reported, "complete_bands_and_total": known, "visible_bands": len(seen),
            "all_enrollments_lower_bound": lo, "all_enrollments_upper_bound": hi}


def controls(rows):
    check(set(rows) == set(TYPES), "I3 selection")
    return {key: analyze(rows[key]) for key in TYPES}
