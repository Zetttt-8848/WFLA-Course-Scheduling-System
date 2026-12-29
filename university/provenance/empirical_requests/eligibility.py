"""Keep historical major rules, cohorts and admission routes separate from seat requests."""

from __future__ import annotations

from pathlib import Path

from ...baseline.replay import population
from ...campus.protocol import digest
from ..relocations.review import NONE, read, require
from .eligibility_check import FIELDS, PAPER, SCHOOLS, SHA

HERE = Path(__file__).resolve().parent
CHECKSUM = "396450603f3a9f5485c632847d78f826a6bd79804627e8ecb5a8ceb93f8c5efd"


def totals(rows):
    return [sum(col) for col in zip(*rows)]


def _counts(values, n):
    require(len(values) == len(FIELDS) and sum(values) == n
            and all(type(k) is int and k >= 0 for k in values), "Invalid category counts")


def validate(x):
    require(x["evidence_type"] == "real_partial" and x["status"] == "reference_only"
            and set(x).isdisjoint(NONE), "Wrong status")
    require(x["author_pdf"] == PAPER and x["sha256"] == SHA
            and x["columns"] == FIELDS and len(x["fields"]) == 5, "Source changed")
    panels = x["results"]["panels"]
    covered = set(x["policy_sources"])
    require(covered == {"bc.edu", "bu.edu"} and set(panels) == set(SCHOOLS),
            "Wrong supplementary routes or historical years")
    for year, panel in panels.items():
        rows, cols = panel["campuses"], panel["fields"]
        require(set(rows) == {v + ".edu" for v in SCHOOLS[year]}
                and covered.isdisjoint(rows), "Wrong source to school mapping")
        covered.update(rows)
        require(len(cols) == len(x["fields"]), "Field omitted")
        for cells in rows.values():
            _counts(cells, len(cols))
        for cells in cols:
            _counts(cells, len(rows))
        require(totals(rows.values()) == totals(cols), "Marginals disagree")
    require(covered == {s["domain"] for s in population()}, "Population mismatch")
    full, *campuses = x["results"]["study"]
    require(len(campuses) == len(x["cohorts"]) == 4 and totals(campuses) == full,
            "Study totals disagree")
    require(all(0 < events < retained <= obs for events, obs, retained in campuses),
            "Unordered study counts")
    require(set(x["study_order"]) & covered == {"berkeley.edu", "ucdavis.edu"},
            "Incorrect project overlap")
    require(digest(x) == CHECKSUM, "Review changed evidence")
    return x


def load():
    return validate(read(HERE / "eligibility.json"))


def summarize(panel):
    rows = panel["campuses"]
    missing, blank, grade, application, both, direct = totals(rows.values())
    return dict(campuses=len(rows), slots=len(rows)*5, absent=missing, unmarked=blank,
                offered=len(rows)*5 - missing, marked=grade + application + both + direct,
                grade=grade + both, application=application + both, both=both, direct=direct,
                any_mark=sum(sum(v[2:]) > 0 for v in rows.values()))


def study_subset(x):
    return totals(row for key, row in zip(x["study_order"], x["results"]["study"])
                  if key in {s["domain"] for s in population()})


def progress_rows():
    x = load()
    base = dict(term="review-" + x["checked"], evidence_type=x["evidence_type"],
                status=x["status"], run_id=x["schema"],
                artifact_path="university/provenance/empirical_requests/ELIGIBILITY.md", **NONE)
    for year, panel in x["results"]["panels"].items():
        for school, v in sorted(panel["campuses"].items()):
            yield dict(school_id=school, scenario_id="historical_major_admission_screen",
                       coverage=dict(source_year=int(year), programs_screened=sum(v),
                                     unavailable=v[0], unmarked=v[1], marked=sum(v[2:]),
                                     person_level_eligibility=False),
                       blocker="major_policy_counts_without_request_or_individual_eligibility_history",
                       **base)
    for school in sorted(x["policy_sources"]):
        yield dict(school_id=school, scenario_id="business_school_transfer_route",
                   coverage=dict(transfer_routes=1, person_level_eligibility=False),
                   blocker="intra_university_transfer_policy_without_applicant_or_seat_records",
                   **base)
