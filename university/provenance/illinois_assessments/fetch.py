"""Opt-in document replay. Keep only comparisons in memory, without a source cache."""

from __future__ import annotations

import re
from hashlib import sha256
from unicodedata import normalize
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser

from ..atlanta_honors.fetch import AGENT, download
from .review import DESIGNS, METRICS, UNITS, observation, require


def permitted_delay(url):
    parsed = urlsplit(url)
    root = parsed.scheme + "://" + parsed.netloc
    try:
        policy = download(root + "/robots.txt", 6, "text/plain").decode("utf8")
    except HTTPError as err:
        if err.code != 404:
            raise
        return 6
    rules = RobotFileParser()
    rules.parse(policy.splitlines())
    require(rules.can_fetch(AGENT, url), "Review updated access policy")
    rate = rules.request_rate(AGENT)
    return max(6, 1 + (rules.crawl_delay(AGENT) or 0), 1 + rate.seconds if rate else 0)


def metric_rows(page, split):
    """Read six printed rows on one page. Keep decimal tokens verbatim."""
    row = r"(\d+\.\d+)"
    body = row + (r" \(stddev " + row + r"\)" if split else "")
    pattern = r"(?:RMSE|MAE|Median AE) " + " ".join([body] * (2 if split else 4))
    found = re.findall(pattern, page)
    require(len(found) == 6, "Unexpected ASEE 2017 layout")
    return {unit: {m: list(found[3 * i + j]) for j, m in enumerate(METRICS)}
            for i, unit in enumerate(UNITS)}


def verify(data, paper, x):
    spec = x["documents"][paper]
    require(data.startswith(b"%PDF-") and sha256(data).hexdigest() == spec["sha256"],
            "Review changed paper before using numbers")
    import pymupdf

    with pymupdf.open(stream=data, filetype="pdf") as doc:
        require(len(doc) == spec["pages"] and not doc.needs_pass, "Locked or changed paper")

        def page(n):
            return " ".join(normalize("NFKC", doc[n - 1].get_text("text")).split())

        if paper == "lats2016":
            p = page(4)
            d = x["capacity_lats2016"]
            values = [d["pct_per_slot"][name][metric] for metric in ("median_ae", "mae", "rmse")
                      for name in ("full", "uniform")]
            require(re.findall(r"(\d+\.\d+)%", p.split("Table 1:")[0]) == values
                    and "Model Uniform" in p and f'({d["normalizer"]} students)' in p
                    and f'{d["courses_large"]} different large-enrollment' in page(2), "Recheck L@S")
        elif paper == "asee2016":
            d = x["semester_context_asee2016"]
            facts = (f'{d["courses_large"]} large enrollment', f'{d["unique_students_gt"]:,} unique',
                     f'{d["exams_taken_gt"]:,} exams', f'{d["general_seats"]} seats',
                     f'another {d["separate_reduced_distraction_seats"]} seats',
                     f'{d["finals_week_temporary"]}-seat', f'{d["part_time_proctors"]} part-time',
                     f'{d["daily_planning_ceiling_pct"]}% capacity')
            p, q = page(3), page(5)
            require(all(f in p for f in facts) and "September 1st to December 12th" in page(4),
                    "Recheck ASEE 2016 facility context")
            b = x["behavior_asee2016"]
            exact, lower = b["reported_pct"], b["strictly_over_pct"]
            facts = (f'{exact["cancelled_reservations"]}% of reservations',
                     f'{exact["student_exam_instances_unchanged"]}% of times',
                     f'{b["change_cutoff_hours"]} hour before', "within 3 days", "within 24 hours")
            require(all(f in q for f in facts) and all(f"over {v}%" in q for v in lower.values()),
                    "Recheck behavior and thresholds")
        else:
            require(paper == "asee2017", "Unexpected paper")
            approx = x["aggregate_asee2017"]["approx_reservations"]
            require(f'{approx:,} student reservations' in page(2) and "final reservation" in page(8),
                    "Recheck paper scope")
            for index, (key, n) in enumerate(zip(DESIGNS, (9, 11))):
                rows = metric_rows(page(n), bool(index))
                require(all(rows[u] == x[key][u] for u in UNITS), "Review printed metrics")


def replay():
    x = observation()["details"]
    for key, spec in x["documents"].items():
        url = spec["url"]
        verify(download(url, permitted_delay(url), "application/pdf"), key, x)
        print(key, spec["sha256"], flush=True)


if __name__ == "__main__":
    replay()
