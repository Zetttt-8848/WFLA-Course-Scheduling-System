"""Screen program and course counts without assigning unobserved personal outcomes."""

from __future__ import annotations

from pathlib import Path

from ...campus.protocol import digest
from ..relocations.review import NONE, read, require

HERE = Path(__file__).resolve().parent
CHECKSUM = "f36370a56845a290820c2ee96e4e9c7ede469a321de2c99e20ac999848f8e67b"


def denominator_bounds(num, pct):
    """Invert (2p−1)d ≤ 200n < (2p+1)d for positive integers."""
    require(type(num) is int and type(pct) is int and min(num, pct) > 0, "Positive integers only")
    a, b = 200*num // (2*pct + 1) + 1, 200*num // (2*pct - 1)
    require(a <= b, "No compatible denominator")
    return a, b


def validate(x):
    p, s = x["princeton"], x["stanford"]
    require(p["school"] == "princeton.edu" and s["school"] == "stanford.edu"
            and x["evidence_type"] == "real_partial" and x["status"] == "reference_only"
            and set(x).isdisjoint(NONE), "Unexpected outcome or school")
    require(set(p["term_data"]) == {"2009-fall", "2010-spring"}
            and len(set(p["terms"])) == 3, "Expected two terms and one repeated account")
    require(all(0 < students <= courses * p["cap_per_seminar"]
                for courses, students in p["term_data"].values()), "Over stated limit")
    require(s["fall_applicant_fields"] == ["reported_applicants", "percentage_of_class",
                                          "percentage_change"], "Wrong measure")
    w = s["winter_2013"]
    require(sum(w["closed_as_grouped"]) == w["closed"]
            and sum(w["below_half_as_grouped"]) == w["below_half"], "Subgroups differ")
    require(digest(x) == CHECKSUM, "Check the public sources before changing the data")
    return x


def load():
    return validate(read(HERE / "seminars.json"))


def derive(x):
    validate(x)
    p, s = x["princeton"], x["stanford"]
    counts, enrolled = zip(*p["term_data"].values())
    t = p["applicants_strictly_above"] + 1
    assumed_caps = [c*p["cap_per_seminar"] for c in (p["offerings"], sum(counts))]
    fp = {k: {"class": denominator_bounds(n, rate),
              "previous": denominator_bounds(n, 100 + change)}
          for k, (n, rate, change) in s["fall_2012"].items()}
    w = s["winter_2013"]
    return dict(minimum_applications=t, terms=sum(counts), observed=sum(enrolled),
                person_interval=(max(enrolled), sum(enrolled)),
                unresolved_if_distinct=max(0, t - sum(enrolled)),
                min_unique_if_twice=(t+1)//2,
                unresolved_if_twice=max(0, (t+1)//2 - sum(enrolled)),
                capacities=assumed_caps, conditional_gaps=[max(0, t - n) for n in assumed_caps],
                photo_gap=max(0, p["photo_wait"] - p["photo_places"]),
                fall=fp, states_unknown=w["courses"] - w["closed"] - w["below_half"])


def progress_rows():
    x = load()
    p, s = x["princeton"], x["stanford"]
    common = dict(evidence_type=x["evidence_type"], status=x["status"], run_id=x["schema"],
                  artifact_path="university/provenance/empirical_requests/SEMINARS.md", **NONE)
    for term, (seminars, participants) in p["term_data"].items():
        yield dict(school_id=p["school"], term=term, scenario_id="historical_first_year_seminars",
                   coverage=dict(seminars=seminars, reported_participation=participants,
                                 term_application_denominator=False),
                   blocker="program_applications_reported_annually_only", **common)
    yield dict(school_id=p["school"], term="review-" + x["checked"],
               scenario_id="photography_reported_queue",
               coverage=dict(waiting=p["photo_wait"], places=p["photo_places"], exact_snapshot=False),
               blocker="reported_course_queue_without_individual_dispositions", **common)
    y = s["fall_2012"]
    yield dict(school_id=s["school"], term="2012-fall", scenario_id="introsem_applicant_counts",
               coverage=dict(first_year=y["first_year"][0], sophomore=y["sophomore"][0],
                             applicant_links=False), blocker="two_reported_counts_without_linked_selections",
               **common)
    w = s["winter_2013"]
    yield dict(school_id=s["school"], term="2013-winter", scenario_id="introsem_status_counts",
               coverage=dict(seminars=w["courses"], closed=w["closed"], below_half=w["below_half"]),
               blocker="observed_states_without_complete_application_or_drop_history", **common)
