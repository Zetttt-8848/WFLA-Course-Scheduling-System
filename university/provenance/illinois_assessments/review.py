"""Keep different reservation populations, rounding scales and test designs separate."""

from __future__ import annotations

from datetime import datetime
from fractions import Fraction as F
from math import ceil, floor
from pathlib import Path
import re

from ..relocations.review import NONE, digest, official, read, require

HERE = Path(__file__).resolve().parent
FROZEN = "3ff0891bae52ace7b8b72a690ede69a26ec495c224496a96cfb16cfd808c1a6c"
METRICS = ("rmse", "mae", "median_ae")
UNITS = ("slot", "day")
DESIGNS = ("fit_asee2017", "resampling_asee2017")


def load():
    x = read(HERE / "sources.json")
    require(digest(x) == FROZEN, "Reviewed source or transcription changed")
    return x


def interval(value):
    """Inclusive nearest-place envelope, without assuming a rounding tie rule."""
    require(isinstance(value, str) and re.fullmatch(r"[0-9]+\.[0-9]{1,8}", value),
            "Preserve printed decimal places")
    half = F(1, 2 * 10 ** len(value.partition(".")[2]))
    require(F(value) > half, "Denominator or error close to zero")
    return F(value) - half, F(value) + half


def scale_check(x):
    """Find the complete range of possible common scales in a two-table comparison."""
    old, new = x["capacity_lats2016"], x["fit_asee2017"]
    bounds = []
    for name in ("uniform", "full"):
        i = new["columns"].index(name)
        for metric in METRICS:
            p0, p1 = interval(old["pct_per_slot"][name][metric])
            e0, e1 = interval(new["slot"][metric][i])
            bounds.append((100 * e0 / p1, 100 * e1 / p0))
    lo, hi = max(t[0] for t in bounds), min(t[1] for t in bounds)
    require(0 < lo <= old["normalizer"] <= hi, "Published scale incompatible with later errors")
    return dict(pairs=len(bounds), lower=str(lo), upper=str(hi),
                first_integer=ceil(lo), last_integer=floor(hi))


def comparisons(x):
    result = {}
    for key in DESIGNS:
        split = key == DESIGNS[1]
        d = x[key]
        if split:
            require(d["train_pct"] + d["test_pct"] == 100 and d["random_splits"] == 16,
                    "Review the published split design")
        full = d["columns"].index("full_mean" if split else "full")
        base = d["columns"].index("uniform_mean" if split else "uniform")
        result[key] = {}
        for unit in UNITS:
            reductions, reversals = {}, {}
            for metric in METRICS:
                values = d[unit][metric]
                require(len(values) == len(d["columns"]) == 4, "Malformed error table")
                for v in values:
                    interval(v)
                baseline = F(values[base])
                reductions[metric] = str(1 - F(values[full]) / baseline)
                if not split:
                    above = [col for col, v in zip(d["columns"], values) if F(v) > baseline]
                    if above:
                        reversals[metric] = above
            result[key][unit] = dict(relative_reduction=reductions, worse_than_uniform=reversals)
    return result


def observation():
    x = load()
    key = x["school_id"]
    require(key == "illinois.edu" and official(key, x["abstract"]), "Review school domain")
    for paper in x["documents"].values():
        require(official(key, paper["url"]) and paper["url"].endswith(".pdf")
                and re.fullmatch("[a-f0-9]{64}", paper["sha256"]), "Review paper record")
        require(datetime.fromisoformat(paper["first_checked"]) < datetime.fromisoformat(paper["confirmed"]),
                "Source confirmation sequence changed")
    for section, d in x.items():
        if isinstance(d, dict) and "pages" in d:
            limit = x["documents"][section.rsplit("_", 1)[-1]]["pages"]
            require(all(type(p) is int and 1 <= p <= limit for p in d["pages"]), "Bad paper locator")
    return dict(schema=x["schema"], school_id=key, term=x["term"], details=x,
                digest=FROZEN, scale=scale_check(x), comparisons=comparisons(x),
                status="reference_only", evidence_type="real_partial",
                holdout_eligible=False, deduplicated_request_count=None, **NONE)


def example_histogram(hist):
    """Keys are changes per hypothetical student-exam chain, counts are chains."""
    require(isinstance(hist, dict) and hist and all(type(k) is int and k >= 0 and
            type(v) is int and v > 0 for k, v in hist.items()), "Malformed synthetic histogram")
    kept = sum(hist.values())
    cancelled = sum(k * v for k, v in hist.items())
    return dict(chains=kept, bookings=kept + cancelled, cancellations=cancelled,
                no_changes=hist.get(0, 0), multiple_changes=sum(v for k, v in hist.items() if k >= 2),
                counts_by_changes={str(k): v for k, v in sorted(hist.items())})


def build():
    observed = observation()
    target = observed["details"]["behavior_asee2016"]["reported_pct"]
    demos = [example_histogram(h) for h in ({0: 1682, 1: 336, 2: 882}, {0: 1682, 1: 777, 3: 441})]
    for y in demos:
        require(100 * y["cancellations"] == target["cancelled_reservations"] * y["bookings"]
                and 100 * y["no_changes"] == target["student_exam_instances_unchanged"] * y["chains"],
                "Denominator mismatch in illustrative arithmetic")
    return dict(evidence=observed, illustrative_histograms=demos,
                histogram_type="synthetic_arithmetic_only", status="reference_only",
                holdout_eligible=False, **NONE)


def progress_rows():
    obs = observation()
    a = obs["details"]["semester_context_asee2016"]
    yield dict(school_id=obs["school_id"], term=obs["term"], scenario_id="public_exam_booking_evidence",
               run_id=obs["schema"], status=obs["status"], evidence_type=obs["evidence_type"],
               coverage=dict(papers=len(obs["details"]["documents"]), courses_asee2016=a["courses_large"],
                             unique_students_gt=a["unique_students_gt"], exams_taken_gt=a["exams_taken_gt"],
                             compatible_error_pairs=obs["scale"]["pairs"]),
               blocker="exam_reservation_summaries_lack_person_level_course_requests_and_denials",
               artifact_path="university/provenance/illinois_assessments/README.md", **NONE)
