"""Public curricular evidence only. No university acceptance figures."""
from . import report


def progress_rows():
    info = report.verify()
    checks = info["independent_review"]
    yield dict(school_id=info["school_id"],term="catalog-2026-27-current-family",
               scenario_id="boston_university_bulletin_calendar",run_id="bu-calendar-"+info["checked"].replace("-",""),
               evidence_type="real_partial",status="reference_only",
               coverage=dict(archived_bulletin_addresses=info["archived_addresses"],
                             canonical_sources=info["canonical_sources"],
                             directory_records_with_year_codes=info["records_with_year_codes"],
                             distinct_outlines=info["outlines"],
                             semester_credit_checks=info["printed_credit_checks"],
                             program_credits_to_reconcile=checks["degree_credits_need_review"],
                             research_options=info["conditional_research_rows"]),
               K=None,N=None,hard_violations=None,pass_95=None,
               blocker="published_study_sequences_only_missing_student_requests_staff_sections_and_effective_rules",
               artifact_path="university/catalogs/pathways/bu_calendar/README.md")
