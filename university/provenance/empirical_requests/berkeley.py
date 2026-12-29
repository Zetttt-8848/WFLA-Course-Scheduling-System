"""Bound aggregate forced-choice counts from a published graph and binomial interval code."""

from __future__ import annotations

from decimal import Decimal
from functools import lru_cache
from math import ceil, erfc, exp, floor, lgamma, log, log1p, sqrt
from pathlib import Path

from ...campus.protocol import digest
from ..relocations.review import NONE, read, require

HERE = Path(__file__).resolve().parent
CHECKSUM = "94851122ad34c1254515d8badb653ef4e2993a96d8cffe0df075191af39c7df1"
# Each tolerance is measured in thousandths of a PDF point, on the vertical axis.
TOLERANCES = (5, 10, 20, 50, 100)
DEFAULT = 10


def validate(x):
    require(x["scope"] == "one_college_forced_choices" and x["school_id"] == "berkeley.edu"
            and x["status"] == "reference_only" and x["evidence_type"] == "real_partial"
            and set(x).isdisjoint(NONE), "Unexpected outcome or scope")
    d = x["design"]
    require(all(type(v) is int and v > 0 for v in d.values()), "Expected positive design counts")
    require(d["participants"] == d["year_one"] + d["later"], "Different standing composition")
    require(d["participants"] * (d["university_pairs"] + d["college_pairs"])
            == d["table1_ratings"] == d["table3_ratings"], "Paper counts changed")
    require(all(d["protocol_" + group] == d["procedure_" + group]
                for group in ("control", "intervention")), "Protocol and procedure changed")
    fig = x["figure"]
    require(fig["confidence_pct"] == 95 and fig["grid_percent"] == list(range(40, 80, 5))
            and len(fig["grid_y"]) == 8 and all(type(v) is int and v > 0 for v in fig["grid_y"])
            and all(a > b for a, b in zip(fig["grid_y"], fig["grid_y"][1:])), "Invalid vertical scale")
    require([(m["less_predicted"], m["less_credit"]) for m in fig["marks"]]
            == [(False, False), (True, False), (True, True)], "Unexpected bin")
    for m in fig["marks"]:
        require(type(m["less_predicted"]) is bool and type(m["less_credit"]) is bool
                and all(type(m[k]) is int for k in ("bar_top", "dot_top", "dot_bottom", "bar_bottom"))
                and 0 < m["bar_top"] < m["dot_top"] < m["dot_bottom"] < m["bar_bottom"],
                "Invalid dot or confidence limits")
    return x


def load():
    x = validate(read(HERE / "berkeley.json"))
    require(digest(x) == CHECKSUM, "Recheck source evidence")
    return x


def calibration(fig):
    """Least squares y = intercept - slope * p, in PDF points."""
    p = [v / 100 for v in fig["grid_percent"]]
    y = [v / 1_000_000 for v in fig["grid_y"]]
    xp, yp = sum(p) / len(p), sum(y) / len(y)
    slope = sum((v - xp) * (yp - w) for v, w in zip(p, y)) / sum((v - xp) ** 2 for v in p)
    intercept = yp + slope * xp
    residual = max(abs(intercept - slope * v - w) for v, w in zip(p, y))
    require(slope > 0 and residual < min(TOLERANCES) / 1000, "Figure ticks inconsistent with linear axis")
    return intercept, slope, residual


def _tail(n, k, p):
    """P(X >= k), using the mass at k and ratios of adjacent masses."""
    value = exp(lgamma(n + 1) - lgamma(k + 1) - lgamma(n - k + 1)
                + k * log(p) + (n - k) * log1p(-p))
    result = value
    odds = p / (1 - p)
    for i in range(k + 1, n + 1):
        value *= odds * (n - i + 1) / i
        result += value
        if value < 1e-16:
            break
    require(abs(result - 0.025) > 1e-10, "Numerically ambiguous tail comparison")
    return result


def _covers(n, k, p, d):
    # The tail is increasing in p. Its .025 root must be within [p-d,p+d].
    return _tail(n, k, p - d) < .025 < _tail(n, k, p + d)


@lru_cache(maxsize=32)
def _matches(intercept, slope, dot, bottom, top, limit, tolerance):
    q = (intercept - dot) / slope
    lower = (intercept - bottom) / slope
    upper = (intercept - top) / slope
    d = tolerance / 1000 / slope
    require(d < lower < q < upper < 1 - d and lower + 2*d < q and q + 2*d < upper,
            "Counts must be interior with separated interval ends")
    rows = []
    for n in range(1, limit + 1):
        # Integer k can only agree with the dot if k/n lies inside q ± d.
        for k in range(ceil((q - d) * n - 1e-10), floor((q + d) * n + 1e-10) + 1):
            if _covers(n, k, lower, d) and _covers(n, n - k, 1 - upper, d):
                rows.append((k, n))
    return tuple(rows)


def candidates(x, tolerance=DEFAULT):
    require(type(tolerance) is int and tolerance in TOLERANCES, "Unregistered tolerance")
    fig, d = x["figure"], x["design"]
    limit = d["participants"] * (d["protocol_control"] + d["protocol_intervention"])
    a, b, _ = calibration(fig)
    return tuple(_matches(a, b, (v["dot_top"] + v["dot_bottom"]) / 2e6,
                          v["bar_bottom"] / 1e6, v["bar_top"] / 1e6, limit, tolerance)
                 for v in fig["marks"])


def derive(x):
    validate(x)
    d = x["design"]
    planned = d["participants"] * (d["protocol_control"] + d["protocol_intervention"])
    by_tolerance = {t: candidates(x, t) for t in TOLERANCES}
    groups = by_tolerance[DEFAULT]
    require(all(len(g) == 1 for g in groups), "Ambiguous default reading")
    matches = [g[0] for g in groups]
    plotted = sum(n for k, n in matches)
    require(plotted <= planned and plotted <= d["table3_ratings"], "Figure exceeds design")
    odds = {k: Decimal(v) for k, v in x["table3"].items()}
    visible = {name: odds[name] * odds[name + "_visible"] for name in ("credit", "predicted")}
    pvalues = {name: erfc(sqrt(float(chi2) / 2)) for name, (chi2, _) in x["table2"].items()}
    return dict(planned=planned, discrepancy=planned - d["table3_ratings"], fits=by_tolerance,
                course_excess_over_shared_pairs=d["courses_with_predictions"] -
                2 * (d["procedure_control"] + d["procedure_intervention"]),
                plotted=plotted, selected_a=sum(k for k, _ in matches),
                planned_intervention_gap=d["participants"] * d["protocol_intervention"] - plotted,
                residual_control_if_common=d["table3_ratings"] - plotted,
                odds_visible=visible, chi2_probabilities=pvalues)


def progress_rows():
    source = load()
    d = source["design"]
    yield dict(school_id=source["school_id"], term="review-" + source["checked"],
               scenario_id="workload_choice_experiment", run_id=source["schema"],
               evidence_type=source["evidence_type"], status=source["status"], **NONE,
               coverage=dict(one_college=True, experimental_choices=True, participants=d["participants"],
                             rated_pairs_reported=d["table3_ratings"], enrollment_observed=False),
               blocker="forced_choices_without_registration_or_resource_records",
               artifact_path="university/provenance/empirical_requests/BERKELEY.md")
