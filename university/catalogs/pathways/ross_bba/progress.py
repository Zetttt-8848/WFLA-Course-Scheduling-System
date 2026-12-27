"""A single reference-only ledger entry. No synthetic cohorts enter acceptance."""
from . import report


def progress_rows():
    info = report.verify()
    winter = info["winter_2027"]
    yield dict(school_id=info["school_id"],term="2027-winter",scenario_id="ross_bba_linked_core",
               run_id="ross-bba-" + info["checked"].replace("-",""),
               evidence_type="real_partial",status="reference_only",
               coverage=dict(direct_entry_bulletins=len(info["version_comparison"]),
                             academic_year=info["academic_year"],
                             published_first_year_pairs=winter["listed_pairs"],
                             hypothetical_link_checks=winter["hypothetical_transitions"]),
               K=None,N=None,hard_violations=None,pass_95=None,
               blocker="published_registration_rules_only_no_seats_user_assignments_or_approved_moves",
               artifact_path="university/catalogs/pathways/ross_bba/README.md")
