"""Conditional checks on historic Chicago bids and Dartmouth queue changes."""

from __future__ import annotations

from fractions import Fraction
from itertools import combinations, product
from pathlib import Path

from ...campus.protocol import digest
from ..relocations.review import NONE, read, require

HERE = Path(__file__).resolve().parent
CHECKSUM = "8682e2d6f1d23eea64a4bf29ea2fb539f8ea9c9727b73e55373d5f067eb51dbf"


def validate(x):
    c, d = x["chicago"], x["dartmouth"]
    require(x["status"] == "reference_only" and x["evidence_type"] == "real_partial"
            and set(x).isdisjoint(NONE) and c["school_id"] == "uchicago.edu"
            and d["school_id"] == "dartmouth.edu", "Wrong outcome or scope")
    require(sum(d["course_load_whole_percent"].values()) == 100, "Wrong load split")
    require(c["bid_week"] < c["limit_revision_week"]
            and c["historical_max_bids"] < c["current_rank_limit"], "Wrong phase or edition")
    require(digest(x) == CHECKSUM, "Recheck the dated sources")
    return x


def load():
    return validate(read(HERE / "rounds.json"))


def count_bounds(n, total, limit, threshold):
    """Sharp number of people with threshold or more bids, given 1..limit each."""
    require(all(type(v) is int for v in (n, total, limit, threshold)) and n > 0
            and n <= total <= n*limit and 2 <= threshold <= limit, "Invalid ballot assumptions")
    extra = total - n*(threshold-1)
    slots = limit-threshold+1
    return max(0, (extra+slots-1)//slots), min(n, (total-n)//(threshold-1))


def priority_pairs(years, ranks):
    """Diagnostic interpretations for a single non-Core seat with ordinary eligibility."""
    require(type(years) is int and type(ranks) is int and 1 <= years <= 4 and 1 <= ranks <= 10,
            "Invalid comparison domain")
    choices = list(product(range(1, years+1), range(1, ranks+1)))
    changed, total = 0, 0
    for (i, a), (j, b) in combinations(choices, 2):
        by_year = (-i, a) < (-j, b)
        by_rank = (a, -i) < (b, -j)
        total += 1
        changed += by_year != by_rank
    return total, changed


def load_examples(m):
    """Arithmetic witnesses at the open ends of the mean-load range. No actual cohort."""
    require(type(m) is int and m >= 2, "Witness scale must exceed one")
    n = 200*m
    low = (15*m-1, 170*m+1, 15*m)
    high = (13*m, 170*m+1, 17*m-1)
    return n, low, high


def derive(x):
    validate(x)
    c, d = x["chicago"], x["dartmouth"]
    sc, g = c["approximate_scale"], d["govt5"]
    k, total = c["historical_max_bids"], sc["bids"]
    n = sc["undergraduates"]
    limits = {j: count_bounds(n, total, k, j) for j in range(2, k+1)}
    before, after = g["early_queue_strictly_above"] + 1, g["later_queue"]
    lo = d["course_load_whole_percent"]["2"]
    hi = d["course_load_whole_percent"]["4"]
    mean = 3 + Fraction(hi-lo, 100)
    return dict(conditional_thresholds=limits, rank_test=priority_pairs(4, k),
                min_net_exit=before-after, min_decline=Fraction(before-after, before),
                load=mean, endpoints=(mean-Fraction(1, 100), mean+Fraction(1, 100)))


def progress_rows():
    x = load()
    c, d = x["chicago"], x["dartmouth"]
    common = dict(evidence_type=x["evidence_type"], status=x["status"], run_id=x["schema"],
                  artifact_path="university/provenance/empirical_requests/ROUNDS.md", **NONE)
    yield dict(school_id=c["school_id"], term="review-" + x["checked"],
               scenario_id="historical_bid_and_capacity_rounds",
               coverage=dict(publication_year=2010, approximate_counts=True, verified_term=False,
                             historical_bid_limit=c["historical_max_bids"]),
               blocker="approximate_bid_volume_without_request_or_assignment_records", **common)
    yield dict(school_id=d["school_id"], term="2005-winter", scenario_id="course_queue_change",
               coverage=dict(earlier_wait_strictly_above=d["govt5"]["early_queue_strictly_above"],
                             later_wait=d["govt5"]["later_queue"], queue_to_seat_links=False),
               blocker="published_waitlist_change_without_membership_or_enrollment_history", **common)
