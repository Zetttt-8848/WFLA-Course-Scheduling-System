"""One unscored synthetic ledger observation per calendar and registered weighting rule."""
from ..campus.protocol import digest
from . import calendar_comfort_study as study
from .calendar_comfort import WEIGHTS
from .oracle import require

OBSERVED = "5ab2adaa5d411f3ca67621b2ddf808543dc46fb4c1be416a710baa9c486ce528"


def progress_rows():
    records = study.read(study.ARCHIVE)
    require(digest(records) == OBSERVED, "Published comparative results changed")
    study.validate(records)
    for row in records["results"]:
        initial = row["result"]["source"]
        identity = row["attempt"]["identity"]
        timing = row["timing"] or {}
        outcomes = row["result"]["candidates"]
        for rule, pair in WEIGHTS.items():
            candidate = outcomes.get(rule)
            role = candidate["roles"] if candidate else {}
            cover = dict(source_K=initial["K"], source_status=initial["status"],
                         source_threshold=initial["threshold_met"], source_worst_group=initial["worst"],
                         required=initial["required"], required_met=initial["required_met"],
                         first_choices=initial["first_choices"], alternatives=initial["approved_alternatives"],
                         blocked=initial["blocked"], reference=identity["source_row"], demand=identity["demand"],
                         split=identity["split"], weight=list(pair), shared_search=True, timing=timing,
                         peak_mib=row["peak_mib"], failure=row["failure"], scope="fixed_enrollments",
                         domain=row["result"]["domain"], checked=row["result"]["checked"],
                         exhaustive=row["result"]["exhaustive"], categories=row["result"]["coverage"],
                         outcome=candidate)
            yield dict(school_id=row["school"], term="2026-fall", scenario_id="normal",
                       run_id=records["registration"]["id"] + "-" + rule,
                       evidence_type="synthetic", N=initial["N"], K=candidate["K"] if candidate else None,
                       hard_violations=candidate["hard_violations"] if candidate else None, pass_95=None,
                       student_load_p95=role.get("student", {}).get("after"),
                       instructor_load_p95=role.get("instructor", {}).get("after"),
                       coverage=cover, runtime_s=timing.get("proposal_s"),
                       status="exact_fixed_menu" if row["result"]["exhaustive"] else row["result"]["status"],
                       blocker="synthetic_prepublication_only",
                       artifact_path="university/coordination/calendar-comfort-results.json")
