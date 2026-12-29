"""Separate Cal Answers section snapshots and UCLA survey denominators."""

from __future__ import annotations

from fractions import Fraction
from itertools import product
from pathlib import Path

from ...campus.protocol import digest
from ..relocations.review import NONE, read, require

HERE = Path(__file__).resolve().parent
CHECKSUM = "913f7a2e2db3c74144af26d2875bb6156858b08313578aa74b91d8b4c69863c7"


def rounded(k, n, scale=1000):
    """Half up, in tenths of a percentage point unless scale=100."""
    require(type(k) is int and type(n) is int and 0 <= k <= n and n > 0, "Invalid count")
    return (2 * k * scale + n) // (2 * n)


def chart_candidates(n, tenths):
    """All exhaustive four-way counts consistent with the printed percentages."""
    require(len(tenths) == 4 and all(type(p) is int and 0 <= p <= 1000 for p in tenths),
            "Unexpected response scale")
    options = [[k for k in range(n + 1) if rounded(k, n) == p] for p in tenths]
    return tuple(v for v in product(*options) if sum(v) == n)


def validate(x):
    b, u = x["berkeley"], x["ucla"]
    require(x["status"] == "reference_only" and x["evidence_type"] == "real_partial"
            and set(x).isdisjoint(NONE), "Unexpected evidence promotion")
    require(b["scope"] == "lower_division_mathematics_primary" and b["snapshot"] == -6
            and b["fields"] == ["limit", "enrolled", "fill_pct", "queued", "rejected"],
            "Wrong snapshot or metric order")
    selected = {k for k, v in b["offerings_both_years"].items() if v == 1}
    require(len(selected) == 4 and len(b["offerings_both_years"]) == 9
            and set(b["spring_2012_eot"]) == selected, "Coverage drift")
    for term in ("spring_2012", "spring_2013"):
        require(set(b[term]) == selected, "Need every single-offering pair")
        for cells in b[term].values():
            require(len(cells) == 5 and all(type(n) is int and n >= 0 for n in cells)
                    and rounded(cells[1], cells[0], 100) == cells[2], "Invalid section totals")
    require(u["scope"] == "2018_senior_survey" and u["unit"] == "respondents"
            and u["percentage_unit"] == "tenths_of_percent", "Wrong survey scope")
    for n, values in u["ge_item"].values():
        require(chart_candidates(n, values), "No integer reconstruction")
    t = u["tables"]
    for table, (n, codes) in t.items():
        for count, pct in codes.values():
            require(rounded(count, n) == pct, f"Wrong denominator or rate in {table}")
        if table.endswith("b"):
            require(n <= t[table[:-1]][1]["other"][0], "Code base exceeds Other")
    require(digest(x) == CHECKSUM, "Review changed evidence before use")
    return x


def load():
    return validate(read(HERE / "access.json"))


def bounds(queued, rejected):
    """Unknown overlap for two sets within one section at one time."""
    require(all(type(i) is int and i >= 0 for i in (queued, rejected)), "Expected counts")
    return dict(union=(max(queued, rejected), queued + rejected),
                rejected_only=(max(0, rejected - queued), rejected))


def snapshot(rows):
    intervals = [bounds(q, r) for _, _, _, q, r in rows.values()]
    total = {k: tuple(map(sum, zip(*(i[k] for i in intervals)))) for k in intervals[0]}
    return dict(limit=sum(v[0] for v in rows.values()), enrolled=sum(v[1] for v in rows.values()),
                queued=sum(v[3] for v in rows.values()), rejected=sum(v[4] for v in rows.values()),
                **total)


def fill_change(earlier, later):
    """A specified arithmetic path, in percentage points. No causal interpretation."""
    a, b = earlier[:2]
    c, d = later[:2]
    return Fraction(100 * (d - b), a), Fraction(100 * d, c) - Fraction(100 * d, a)


def derive(x):
    validate(x)
    b, u = x["berkeley"], x["ucla"]
    y0, y1 = b["spring_2012"], b["spring_2013"]
    delta = {k: b["spring_2012_eot"][k] - v[1] for k, v in y0.items()}
    tables = u["tables"]
    excess = {k: sum(t[0] for t in vs.values()) - n for k, (n, vs) in tables.items()}
    chart = {k: chart_candidates(n, vs) for k, (n, vs) in u["ge_item"].items()}
    # Code overlap consumes at least one additional count over one code per person.
    c, m = (tables["7b"][1][k][0] for k in ("conflict", "major"))
    require(excess["7b"] >= 0, "Cannot cover the coded base")
    union = (c + m - min(c, m, excess["7b"]), min(c + m, tables["7b"][0]))
    return dict(terms=[snapshot(y0), snapshot(y1)], eot_growth=delta,
                change={k: fill_change(y0[k], y1[k]) for k in y0},
                chart=chart, excess=excess, coded_union_if_complete=union)


def progress_rows():
    x = load()
    common = dict(evidence_type=x["evidence_type"], status=x["status"], run_id=x["schema"],
                  artifact_path="university/provenance/empirical_requests/ACCESS.md", **NONE)
    for year, aggs in zip((2012, 2013), derive(x)["terms"]):
        yield dict(school_id="berkeley.edu", term=f"{year}-spring",
                   scenario_id="cal_answers_math_snapshot",
                   coverage=dict(single_primary_pairs=4, snapshot_week=-6, visible_courses=9,
                                 section_rejections=aggs["rejected"], section_waitlist=aggs["queued"]),
                   blocker="section_totals_without_person_history_or_eligible_request_links", **common)
    tables = x["ucla"]["tables"]
    yield dict(school_id="ucla.edu", term="review-" + x["checked"],
               scenario_id="ucla_ge_cluster_survey",
               coverage=dict(survey_year=2018, cluster_nonreturn_respondents=tables["6"][0],
                             cluster_never_enrolled_respondents=tables["7"][0]),
               blocker="retrospective_responses_without_original_requests_or_supplies", **common)
