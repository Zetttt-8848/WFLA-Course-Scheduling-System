"""Avoid using the pattern or exam denominator for the campus metric."""
from . import report


def progress_rows():
    info = report.verify()
    yield dict(school_id=info["school_id"],term=info["term"],scenario_id="csp_winter_exam_candidates",
               run_id="michigan-winter-csp-20261227",evidence_type=info["reference_type"],
               status="reference_only",K=None,N=None,hard_violations=None,pass_95=None,
               coverage=dict(courses=info["courses"],classes=info["distinct_sections"],
                             weekly_patterns=info["weekly_patterns"],exam_basis=info["exam_basis"],
                             hypothetical_pair_checks=info["section_pairs"]),
               blocker="selective_section_list_no_authorized_links_seats_roster_or_confirmed_exam_assignments",
               artifact_path="university/policies/michigan_winter/README.md")
