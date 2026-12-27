"""Use only published aggregates. Do not ingest student identifiers or individual rankings."""

from __future__ import annotations

from fractions import Fraction
from math import comb
from pathlib import Path

from ..relocations.review import NONE, digest, official, read, require

HERE = Path(__file__).resolve().parent
FROZEN = "4aa31253bfab6017dc92631558c9e920e521ef4dceca00859ab3567f6246a08c"
DEMAND_FIELDS = {
    "princeton.edu": "first_choice_applications",
    "harvard.edu": "applications",
    "northwestern.edu": "students_signed_up",
}


def load():
    x = read(HERE / "facts.json")
    require(digest(x) == FROZEN, "Review changed facts or sources")
    for key, record in x["cases"].items():
        require(all(official(key, url) for url in record["sources"].values()), "Unexpected domain")
    return x


def natural(n):
    require(type(n) is int and n >= 0, "Expected a nonnegative integer")
    return n


def compare_demand(key, record):
    field = DEMAND_FIELDS[key]
    count, slots = natural(record[field]), natural(record["slots"])
    require(count and slots, "Review zero denominator")
    excess = max(0, count - slots)
    observed = record.get("explicit_turnaways")
    out = dict(request_unit=field, quantity=count, advertised_slots=slots,
               excess_over_listed_capacity=excess, advertised_slots_per_unit=str(Fraction(slots, count)),
               reported_turnaways=observed, eventual_unserved=None)
    if key == "princeton.edu":
        require(natural(observed) + slots == count, "Check first choices and turnaways")
        require(record["observed_session_attendees"] == record["teams"] * record["per_team"] == slots,
                "Review the visit description")
        threshold = natural(record["application_share_pct_gt"])
        require(0 < threshold < 100, "Check application share units")
        out["conditional_all_applications_upper"] = (100 * count - 1) // threshold
    else:
        require(observed is None, "A seat gap is not evidence of an individual rejection")
    return out


def scaled(n, total):
    """Nearest tenth in percent units, half up."""
    require(0 <= n <= total and total > 0, "Bad comparison base")
    units = (2000 * n + total) // (2 * total)
    return f"{units // 10}.{units % 10}"


def reconcile(d):
    students, seats = natural(d["students"]), natural(d["per_seminar"])
    ranked = students - natural(d["no_preference"])
    require(0 < ranked <= students and 0 < seats, "Review printed denominator")
    outcomes = {}
    for key, row in d["models"].items():
        require(row["no_preference"] == d["no_preference"], "Different no-preference populations")
        subtotal = sum(natural(row[k]) for k in ("first", "second", "later", "no_preference"))
        top = row["first"] + row["second"]
        by_size = {int(k): natural(v) for k, v in row["occupancy"].items()}
        require(all(0 <= n <= seats for n in by_size), "Impossible room occupancy")
        headcount = sum(n * v for n, v in by_size.items())
        groups = sum(by_size.values())
        whole, submitted = scaled(top, students), scaled(top, ranked)
        outcomes[key] = dict(top_two_tiers=top, rank_total=subtotal, rank_residual=students - subtotal,
                             seminar_total=groups, seminar_residual=d["seminars"] - groups,
                             occupancy_sum=headcount, occupancy_residual=students - headcount,
                             whole_cohort_pct=whole, specified_preferences_pct=submitted,
                             reported_matches_cohort=whole == row["stated_first_or_second_pct"],
                             reported_matches_specified=submitted == row["stated_first_or_second_pct"])
    return dict(cohort=students, preference_base=ranked, no_preference=d["no_preference"],
                nominal_seats=seats * natural(d["seminars"]), reports=outcomes,
                implemented_allocations=None, initial_request_ledger=None)


def removals(d):
    """Over all equal-sized seminar loss sets, count potential moves and residual seats only."""
    a = reconcile(d)["reports"]["exact"]
    require(all(a[k] == 0 for k in ("rank_residual", "occupancy_residual", "seminar_residual")),
            "Only a reconciled aggregate can supply the baseline")
    sizes = sorted(int(s) for s, n in d["models"]["exact"]["occupancy"].items() for _ in range(n))
    rows = []
    for lost in range(len(sizes) + 1):
        capacity = (len(sizes) - lost) * d["per_seminar"]
        rows.append(dict(removed=lost, possible_subsets=comb(len(sizes), lost), remaining_seats=capacity,
                         min_displaced=sum(sizes[:lost]), max_displaced=sum(sizes[len(sizes) - lost:]),
                         unavoidable_seat_deficit=max(0, d["students"] - capacity)))
    return dict(unit="seminar_closure_subsets", evidence_type="synthetic", status="reference_only",
                holdout_eligible=False, rows=rows, **NONE)


def writing_route(outcome, sections, rule):
    """Route one hypothetical same-quarter request without duplicating the writing requirement."""
    require(isinstance(sections, tuple) and len(sections) == len(set(sections)) == rule["ranked_sections_required"]
            and all(isinstance(k, str) and k for k in sections), "Expected seven distinct section keys")
    require(outcome in {"admitted", "waitlisted", "not_admitted"}, "Unknown IntroSem state")
    selected = outcome == "admitted"
    return dict(intro_status=outcome, requirements=1, intro_counts=selected,
                ranked_options_active=0 if selected else len(sections), final_assignment=None)


def build():
    x = load()
    records = x["cases"]
    samples = [writing_route(k, tuple(f"S{i}" for i in range(7)), records["stanford.edu"])
               for k in ("admitted", "waitlisted", "not_admitted")]
    return dict(sources=x, digest=FROZEN, demand={k: compare_demand(k, records[k]) for k in DEMAND_FIELDS},
                literature_check=reconcile(records["cmu.edu"]), illustrative_closures=removals(records["cmu.edu"]),
                hypothetical_writing_routes=samples, status="reference_only", holdout_eligible=False, **NONE)


def progress_rows():
    x = load()
    for key, info in x["cases"].items():
        if key in DEMAND_FIELDS:
            values = compare_demand(key, info)
            coverage = {values["request_unit"]: values["quantity"], "slots": info["slots"]}
            if values["reported_turnaways"] is not None:
                coverage["reported_turnaways"] = values["reported_turnaways"]
        elif key == "cmu.edu":
            coverage = dict(published_cohort=info["students"], seminars=info["seminars"],
                            no_preference=info["no_preference"])
        else:
            coverage = dict(ranked_sections_required=info["ranked_sections_required"])
        yield dict(school_id=key, term=info["term"], scenario_id="public_seminar_demand",
                   run_id=x["schema"] + "_" + key.split(".")[0], status="reference_only",
                   evidence_type="real_partial", coverage=coverage, **NONE,
                   blocker="no_linked_all_course_denominator_or_verified_alternative_outcomes",
                   artifact_path="university/provenance/seminar_demand/README.md")
