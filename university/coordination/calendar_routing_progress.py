"""Synthetic calendar scores and individual limits. No institutional adjudication."""
from . import calendar_routing_study as study
from .study import read


def rows():
    packet = read(study.ARCHIVE)
    study.validate(packet)
    for item in packet["results"]:
        s, identity = item["result"], item["identity"] or {}
        coverage = {k: s.get(k) for k in ("status_solver", "route", "proposed", "candidate_s", "within_memory",
                                         "threshold_met", "raw_arithmetic", "eligible", "all_groups", "worst",
                                         "groups_below", "no_viable_groups", "unreachable", "first_choices",
                                         "approved_alternatives", "required", "required_met", "controls")}
        coverage.update(split=identity.get("split"), calendar=identity.get("calendar"), failure=item["failure"],
                        demand=identity.get("demand"), manifest=identity.get("manifest"),
                        timing=item["timing"], peak_mib=item["peak_mib"])
        peak = {role: s.get("workload", {}).get(role, {}).get("peak", {}).get("p95")
                for role in ("student", "instructor")}
        yield dict(school_id=item["school"], term="2026-fall", scenario_id="normal",
                   run_id=packet["registration"]["id"], evidence_type="synthetic",
                   N=s["N"], K=s["K"], hard_violations=s["hard_violations"], pass_95=None,
                   student_load_p95=peak["student"], instructor_load_p95=peak["instructor"],
                   coverage=coverage, status=s["status"], blocker="synthetic_calendar_regression",
                   runtime_s=s.get("solver_s"), artifact_path="university/coordination/calendar-routing-results.json")


progress_rows = rows
