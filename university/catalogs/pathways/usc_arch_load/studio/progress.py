"""Ledger entry for published teaching intervals with a separate hypothetical grid."""
from __future__ import annotations

import csv
from io import StringIO
import json

from ....verify import require
from . import evidence, report


def progress_rows():
    artifacts = report.files()
    for filename, data in artifacts.items():
        require((evidence.ROOT / filename).read_text("utf-8") == data,
                f"Stale USC changeover review {filename}")
    review = json.loads(artifacts["review.json"])
    scenarios = list(csv.DictReader(StringIO(artifacts["conditions.csv"])))
    gaps = review["common_order_observations"]
    require(all(review[k] is None for k in (
        "sample_season", "co_enrollment", "observed_walk", "route_clearance", "seat_availability",
        "instructor_load", "whole_student_load", "absolute_schedule_feasibility", "pass_95"
    )), "Partial teaching windows cannot establish enrollment, travel or acceptance")
    require(scenarios and all(r[k] == "" for r in scenarios for k in (
        "confirmed_transfer", "approved_move", "recovery", "pass_95"
    )), "Conditional examples cannot be promoted to actual transfers or recoveries")
    yield dict(
        school_id=review["school"], term="2026-fall", scenario_id="architecture_two_day_changeover",
        run_id="usc-architecture-changeover-" + review["checked"].replace("-", ""),
        evidence_type="real_partial", status="reference_only",
        N=None, K=None, pass_95=None, hard_violations=None,
        coverage=dict(
            sample_plan_edition=review["plan_edition"], sample_season=review["sample_season"],
            sample_degree_plans=len(review["programs"]), linked_lines=review["linked_lines"],
            exact_fall_number_lines=review["lines_matching_fall"],
            distinct_fall_sections=review["distinct_sections"],
            printed_gaps_minutes={r["day"]: r["gap"] for r in gaps},
            pending_discussions=len(review["unresolved_components"]["pending_discussions"]),
            hypothetical_transfer_and_delay_cases=len(scenarios),
        ),
        blocker="published_intervals_only_hypothetical_transfers_no_enrollment_routes_or_permissions",
        artifact_path="university/catalogs/pathways/usc_arch_load/studio/README.md",
    )
