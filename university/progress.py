"""Consolidate milestone records without interpreting missing observations as zero."""
import argparse
import json
from pathlib import Path
from .baseline.replay import population
from .policies import progress_rows as calendars
from .campus.protocol import scenarios, SPEC
from .inventory import progress_rows as populations
from .campus.proofs import progress_rows as counterexamples
from .campus.comparison import progress_rows as load_contrasts
from .campus.incidents import progress_rows as minority_test
from .pathways import progress_rows as study_plans, supplemental_progress
from .trials.registry import progress_rows as trial_registry
from .census.populations import progress_rows as campus_sources
from .census.margins import progress_rows as marginal_sources
from .observations.review import progress_rows as timed_evidence
from .policies.travel import progress_rows as travel_evidence
from .trials.archive import progress_rows as diagnostics
from .policies.rice_data import summarize as rice_summary
from .policies.rice_cases import summarize as rice_details
from .trials.remedies import progress_rows as posthoc
from .policies.atlanta import summarize as atlanta_summary
from .policies.rice_reservations import meetings as rice_reservations
from .policies.enrollment import summarize as eligibility_summary
from .trials.locations import progress_rows as location_results
from .hybrid.run import progress_rows as simulated_public
from .hybrid.continuity import progress_rows as continuity
from .scale.runner import progress_rows as nominal_scale
from .scale.intervene import progress_rows as redesign_scale
from .census.faculty_detail import progress_rows as faculty_sources
from .policies.conflict_rules import records as conflict_cards
from .policies.berkeley import summarize as berkeley_summary
from .policies.quarter import summarize as quarter_summary
from .policies.northwestern import summarize as northwestern_summary
from .policies.evidence_index import progress_rows as offering_index
from .catalogs.pathways.combined.coverage import progress_rows as linked_curricula
from .catalogs.pathways.engineering.records import progress_rows as engineering_cohorts
from .catalogs.pathways.transitions.records import progress_rows as transition_sources
from .policies.tufts import progress_rows as tufts_offerings
from .trials.readiness import progress_rows as preparedness
from .policies.components import progress_rows as course_components
from .policies.yale import progress_rows as yale_catalog
from .policies import departments
from .census.faculty_detail.extension import ucla_profile
from .census.faculty_detail.extension import dartmouth
from .policies import brown
from .catalogs.pathways.chicago import records as chicago
from .catalogs.pathways.georgetown import records as georgetown
from .scale import followup as scale_balance
from .policies import boston
from .census.faculty_detail.extension import dplan
from .census.faculty_detail.extension import mit_classes
from .catalogs.pathways.michigan import records as michigan
from .policies import michigan as michigan_classes
from .catalogs.pathways.departments import records as department_plans
from .census.faculty_detail.extension import sections as class_statistics
from .trials import intake
from .trials import expansion
from .trials import reserve
from .catalogs.pathways.viterbi import records as viterbi
from .catalogs.pathways.viterbi26 import records as viterbi26
from .catalogs.pathways.vanderbilt import records as vanderbilt
from .policies import usc_dialogs
from .policies import usc_focus
from .catalogs.pathways.viterbi26 import fall as usc_crosswalk
from .census.faculty_detail.extension import wisconsin_figs, wisconsin_history
from .census.faculty_detail.extension import bc_pairs
from .census.faculty_detail.extension import bc_current
from .madison import registration as fig_design
from .policies import madison as madison_rooms
from .madison import results as fig_scores
from .madison import ledger as fig_reassignments
from .madison import day_ledger as fig_times
from .madison import rest_trials as fig_rest
from .policies import hopkins_cs
from .policies import hopkins, hopkins_rooms
from .policies import hopkins_rules
from .homewood import observation as homewood
from .catalogs.pathways.dornsife import records as dornsife_pathways
from .catalogs.pathways.dornsife_fall import records as dornsife_fall
from .catalogs.pathways.reach6 import coverage as reach6_degrees
from .policies import hopkins_map
from .policies import hopkins_links
from .madison import rest_ledger
from .homewood import ledger as homewood_scores
from .homewood import review as homewood_review
from .census.faculty_detail.extension import berkeley_chem
from .census.faculty_detail.extension import berkeley_load
from .policies import hopkins_coreqs
from .policies import hopkins_foundation
from .catalogs.pathways.harvard import records as harvard_requirements
from .census.faculty_detail.extension import umich_audit
from .homewood import semester_ledger
from .diagrams import design as diagram_grid
from .diagrams import ledger as diagram_results
from .homewood import continuity_grid
from .policies import torrey_math, madison_fig
from .census.faculty_detail.extension import gatech_standing, gatech_credit
from .census.faculty_detail.extension import florida_load
from .catalogs.pathways.illinois import records as uiuc_curriculum
from .catalogs.pathways.reach7 import coverage as reach7_degrees
from .catalogs.pathways.reach8 import coverage as reach8_degrees
from .catalogs.pathways.reach9 import coverage as reach9_degrees
from .catalogs.pathways.reach10 import coverage as reach10_degrees
from .catalogs.pathways.reach11 import coverage as reach11_degrees
from .catalogs.pathways.uva_math import records as uva_math
from .catalogs.pathways.uva_architecture import records as uva_architecture
from .census.faculty_detail.extension import virginia_assistance, chicago_entry
from .policies import austin, austin_notes
from .policies import austin_cns, austin_rotation
from .catalogs.pathways.uva_register import records as uva_register
from .census.faculty_detail.extension import tandon, tandon_cohort, hopkins_cs as hopkins_cs_census
from .berkeley import guard_ledger
from .berkeley import retime_ledger
from .berkeley import days_ledger
from .catalogs.pathways.reach12 import coverage as reach12_degrees
from .catalogs.pathways.reach13 import coverage as reach13_degrees
from .catalogs.pathways.nashville import records as nashville_paths
from .catalogs.pathways.smtd import records as smtd_paths
from .policies import austin_tip, austin_finals, austin_lab_index, austin_updates
from .census.faculty_detail.extension import brown_roles, brown_labs
from .catalogs.pathways.pittsburgh import records as pittsburgh_paths
from .census.faculty_detail.extension import duke_roles, hoya_links, nd_acms, nd_support_paths
from .policies import austin_signature, austin_events, austin_documents, austin_ugs_dates
from .policies import austin_bio_flex, austin_exceptions, austin_enrollment
from .longhorn import neuro_ledger
from .provenance import registry as access_registry
from .coordination import ledger as coordinated
from .coordination import scale_ledger as coordinated_scale
from .coordination import aggregation_study
from .provenance import measure_ledger
from .champaign import ledger as champaign_ledger
from .coordination import bounds_ledger, capacity as capacity_study
from .provenance import room_ledger, teaching
from .provenance.berkeley_demand import metrics as historical_rejections
from .provenance.registration_signals import review as registration_observations
from .coordination import placement_ledger
from .champaign import paired_ledger as paired_rooms
from .champaign import priced_ledger as priced_rooms
from .confirmation import publication as witnessed_rehearsal
from .provenance.rank_audit import review as rank_selection
from .provenance.mit_pilot import bounds as communication_pilot
from .provenance.berkeley_linkage import review as linked_waitlists
from .provenance.relocations import review as room_moves
from .provenance.disruptions import review as institutional_disruptions
from .provenance.brown_blocks import review as brown_room_calendar
from .provenance.continuity import review as campus_continuity
from .provenance.cornell_enrollment import review as ithaca_registration
from .coordination import online_study
from .catalogs.pathways.reach14 import coverage as reach14_degrees
from .coordination import fresh_study
from .provenance.cornell_clocks import review as cornell_clocks
from .relief import ledger as repair_frontier
from .provenance.berkeley_events import review as berkeley_events
from .coordination import readonly_study
from .provenance.archive_screen import review as archive_screen
from .ithaca import release as ithaca_baskets
from .catalogs.pathways.reach15 import coverage as reach15_degrees, decisions as reach15_evidence
from .coordination import new_offerings_study
from .coordination import welfare_study
from .longhorn.neuro_follow import readiness as ut_readiness
from .longhorn.neuro_follow import assessments as ut_assessments
from .showcase.cornell import progress as cornell_merged_slots
from .longhorn.neuro_follow import rechecked as ut_checked_receipts
from .provenance.rice_term import review as rice_section_counts
from .longhorn.neuro_follow import exam_audit as ut_exam_sources
from .longhorn.neuro_follow import mobility as ut_mobility
from .provenance.empirical_requests import seminars as seminar_intakes
from .provenance.empirical_requests import rounds as historic_bid_rows
from .longhorn.neuro_follow import residual as ut_residual
from .provenance.empirical_requests import penn as penn_pgs
from .berkeley import transfer_followup as berkeley_transfer
from .provenance.empirical_requests import eligibility as major_access
from .longhorn.neuro_follow import events as ut_events
from .provenance.empirical_requests import access as uc_access
from .provenance.empirical_requests import berkeley as berkeley_choices
from .provenance.irvine_term import archive as irvine_archive
from .berkeley import linked_followup
from .longhorn import neuro_follow
from .longhorn import interruption as moody_interruption
from .provenance.request_supply import dartmouth as election_summary
from .census import teaching_load
from .provenance.request_supply import channels as request_channels
from .ithaca import cluster_results
from .provenance.request_supply import irvine as request_irvine, counterexample as request_example
from .coordination import calendar_comfort_progress
from .coordination import protected_clocks_progress
from .coordination import conditional_groups_progress
from .provenance.notre_dame_moreau import review as nd_moreau
from .ithaca import weight_results
from .catalogs.pathways import recovery as pathway_recovery
from .catalogs.pathways.recovery import coverage as reach16_degrees
from .coordination import calendar_diagnosis_progress
from .catalogs.pathways.bu_calendar import progress as bu_calendar
from .coordination import physical_changes_progress
from .provenance.seminar_demand import review as seminar_requests
from .coordination import calendar_routing_progress
from .coordination import faculty_cut_progress, advance_progress
from .policies.michigan_winter import progress as umich_winter
from .provenance.illinois_finals import review as illinois_exams
from .coordination import duty_envelope_progress
from .catalogs.pathways.ross_bba import progress as ross_bba
from .windows import publication as calendar_windows
from .coordination import connected_offerings_study, duty_expansion_progress
from .provenance.illinois_assessments import review as illinois_assessments
from .catalogs.pathways.usc_arch_load.studio import progress as studio_windows
from .coordination import duty_progress
from .provenance.atlanta_exams import review as atlanta_exams
from .provenance.mit_calendar import review as historical_mit
from .provenance.atlanta_oscar import review as atlanta_oscar
from .ithaca import second as ithaca_refinement
from .catalogs.pathways.usc_arch_load import progress as usc_windows
from .provenance.atlanta_bookings import review as atlanta_displays
from .provenance.atlanta_honors import review as atlanta_honors
from .census.faculty_detail.extension import section_roles, ta_guides
from .policies import austin_cs312, austin_chemistry
from .catalogs.pathways.usc_media import records as usc_media
from .catalogs.pathways.usc_price import records as usc_price
from .census.faculty_detail.extension import columbia_years, penn_recitations
from .catalogs.pathways.uva_pairs import records as uva_pairs
from .census.faculty_detail.extension import virginia_register, harvard_seas, rice_abet
from .census.faculty_detail.extension import hopkins_roles, hopkins_census
from .policies import austin_neuro, austin_hb, austin_revisions
from .longhorn import occupancy as ut_occupancy, moody as ut_moody
from .catalogs.pathways.thornton import records as thornton
from .census.faculty_detail.extension import cmu_units, cmu_entry, emory_term
from .policies import berkeley_engineering, berkeley_machine_structures
from .policies import berkeley_cbtf, berkeley_room_audit, berkeley_cbtf_bound
from .berkeley import headroom_ledger
from .homewood import fleet_ledger
from .homewood import portfolio_ledger
from .berkeley import burden_ledger
from .catalogs.pathways.uva_engineering import records as uva_engineering
from .catalogs.pathways.uva_chemical import records as uva_chemical
from .census.faculty_detail.extension import virginia_engineering, virginia_link, virginia_arts
from .catalogs.pathways.uva_education import records as uva_education
from .census.faculty_detail.extension import abet_class, gss_support
from .census.faculty_detail.extension import berkeley_college
from .policies import berkeley_extension
from .policies import berkeley_gateway, berkeley_booking
from .census.faculty_detail.extension import berkeley_paths
from .homewood import reserve_grid
from .catalogs.pathways.westwood_load import records as westwood_load
from .catalogs.pathways.westwood_clock import records as westwood_clock
from .census.faculty_detail.extension import berkeley_econ_current, berkeley_econ_bounds, berkeley_econ_paths
from .policies import berkeley_discussions, berkeley_math_dates
from .berkeley import econ_grid
from .berkeley import econ_ledger
from .berkeley import econ_follow
from .homewood import band_ledger
from .homewood import reserve_ledger
from .homewood import color_ledger
from .berkeley import cancel_ledger
from .policies import berkeley_joint_courses
from .catalogs.pathways.drama import records as drama
from .census.faculty_detail.extension import berkeley_econ_finals, berkeley_econ_match
from .berkeley import protect_ledger
from .policies import berkeley_alternative
from .catalogs.pathways.marshall import records as marshall
from .catalogs.pathways.marshall_fall import records as marshall_fall
from .census.faculty_detail.extension import berkeley_econ_history
from .policies import berkeley_capacity, berkeley_load as berkeley_course_load
from .census.faculty_detail.extension import berkeley_econ_dates, washu_term
from .catalogs.pathways.westwood_dates import records as westwood_dates
from .policies import berkeley_physics_links, berkeley_table44
from .census.faculty_detail.extension import berkeley_econ_pairs, college_units, nd_engineering
from .policies import berkeley_space
from .diagrams import equity_ledger
from .viterbi import grid as ise_grid
from .policies import berkeley_joint, berkeley_enrollment
from .census.faculty_detail.extension import wisconsin_credits
from .catalogs.pathways.penn import records as penn_curricula
from .policies import torrey_testing
from .policies import torrey_enrollment
from .census.faculty_detail.extension import wisconsin_colleges, wisconsin_faculty
from .census.faculty_detail.extension import ucsd_reviews
from .policies import torrey_classes, torrey_exams
from .diagrams import transfer_ledger
from .viterbi import room_grid
from .catalogs.pathways.cornell import records as cornell_curricula
from .viterbi import ledger as ise_ledger
from .census.faculty_detail.extension import ucsd_college
from .catalogs.pathways.lsa import records as lsa_curricula
from .policies import berkeley_math, berkeley_windows
from .census.faculty_detail.extension import wake_standing
from .census.faculty_detail.extension import vanderbilt_flow
from .census.faculty_detail.extension import tufts_program
from .viterbi import room_ledger as ise_rooms
from .catalogs.pathways.princeton import records as princeton_curricula
from .policies import berkeley_econ
from .policies import berkeley_staff
from .census.faculty_detail.extension import bu_engineering, bu_bme
from .catalogs.pathways.hydepark import records as chicago_schedules
from .census.faculty_detail.extension import cornell_standing
from .policies import berkeley_catalog
from .homewood import band_grid
from .homewood import recovery_ledger
from .census.faculty_detail.extension import cds_entry, cds_more
from .policies import berkeley_requirements, berkeley_exams
from .catalogs.pathways.westwood import records as ucla_curricula
from .census.faculty_detail.extension import illinois_connections, berkeley_credit
from .census.faculty_detail.extension import virginia_engagements,virginia_space
from .census.faculty_detail.extension import berkeley_data, berkeley_eecs
from .census.faculty_detail.extension import berkeley_physics
from .census.faculty_detail.extension import duke_focus
from .census.faculty_detail.extension import bu_teams
from .policies import usc_witnesses
from .policies import usc_partitions,boston_spaces,hopkins_shuttle
from .catalogs.pathways.annarbor import records as annarbor
from .census.faculty_detail.extension import yale_studies,berkeley_bio
from .catalogs.pathways.virginia import records as virginia
from .policies import level_audit
from .catalogs.pathways.duke import records as duke
from .catalogs.pathways.union import coverage as cumulative
from .policies import emory,usc
from .policies import usc_cases
from .census.faculty_detail.extension import usc as usc_census
from .catalogs.pathways.grainger import records as grainger
from .policies import term_tables
from .census.faculty_detail.extension import e12
from .census.faculty_detail.extension import michigan_pair
from .catalogs.pathways.wharton_sections import records as wharton_sections
from .catalogs.pathways.wharton import records as wharton
from .census.faculty_detail.extension import mit_ocw
from .census.faculty_detail.extension import unc_activity
from .policies import course_cases
from .policies import evidence_union
from .census.faculty_detail.extension import unc_supervision
from .trials import callup
from .census.faculty_detail.extension import northwestern as northwestern_enrollment
from .census.faculty_detail.extension import cornell_cohort
from .catalogs.pathways.emory import records as emory_degrees
from .catalogs.pathways.expanded import coverage as expanded_degrees
from .catalogs.pathways.reach3 import coverage as reach3_degrees
from .catalogs.pathways.reach4 import coverage as reach4_degrees
from .catalogs.pathways.reach5 import coverage as reach5_degrees
from .catalogs.pathways.tufts import records as tufts_pathways
from .policies import san_diego
from .policies import usc_campus
from .census.faculty_detail.extension import brown_overlap
from .census.faculty_detail.extension import irvine_ease
from .catalogs.pathways.tassels import records as tassels
from .census.faculty_detail.extension import brown as brown_enrollment
from .census.faculty_detail.extension import brown_progression,jhu_i3
from .census.faculty_detail.extension import illinois_profile, yale_majors, umich_staff, umich_enrollment, utexas, penn

BASE = Path(__file__).resolve().parent
HEADERS = ("school_id term scenario_id run_id evidence_type coverage N K hard_violations pass_95 "
           "student_load_p95 instructor_load_p95 affected recovered newly_unserved runtime_s status "
           "blocker artifact_path").split()


def row(**values):
    return {**dict.fromkeys(HEADERS), **values}


def historic():
    for s in population():
        yield row(school_id=s["domain"],term="2026-fall",scenario_id="legacy_inventory",
                  run_id="2026-12-19",evidence_type="real_partial", coverage={
                      "paths":len(s["majors"]), "time_examples":len(s["blocks"])},
                  status="reference_only",blocker="no_university_demand",
                  artifact_path="university/baseline/schools.json")


def supplements():
    for key in ("ucla.edu","dartmouth.edu"):
        yield row(school_id=key,term="2026-fall",scenario_id="quarter_offerings",run_id="quarter-20261220",
                  evidence_type="real_partial",coverage=quarter_summary(key),status="reference_only",
                  blocker="unknown_section_dates_and_individual_eligibility",artifact_path="university/policies/QUARTER.md")
    source=BASE/"catalogs"/"pathways"/"samueli"/"data"/"coverage.json"
    eng=json.loads(source.read_text("utf-8"))
    yield row(school_id=eng["school_id"],term=eng["offering_cycle"],
              scenario_id="curriculum_tentative_check",run_id=eng["schema"],evidence_type="real_partial",
              coverage={k:v for k,v in eng.items() if type(v) is int},status="reference_only",
              blocker="sample_plans_and_tentative_offerings_only",artifact_path=source.relative_to(BASE.parent).as_posix())
    boston=BASE/"catalogs"/"pathways"/"boston"/"data"/"coverage.json"
    catalog=json.loads(boston.read_text("utf-8"))
    yield row(school_id=catalog["school_id"],term=catalog["catalog_heading"],
              scenario_id="year_guidance",run_id=catalog["schema"],evidence_type="real_partial",
              coverage={k:v for k,v in catalog.items() if type(v) is int},status="reference_only",
              blocker="prior_year_and_school_links",artifact_path=boston.relative_to(BASE.parent).as_posix())
    yield row(school_id="berkeley.edu",term="2026-fall",scenario_id="eecs_registration",
              run_id="berkeley-20261220",evidence_type="real_partial",coverage=berkeley_summary(),
              status="reference_only",blocker="placeholder_and_mixed_level_and_seating_gaps",
              artifact_path="university/policies/BERKELEY.md")
    stanford=BASE/"catalogs"/"pathways"/"stanford"/"data"/"coverage.json"
    detail=json.loads(stanford.read_text("utf-8"))
    yield row(school_id=detail["school_id"],term=detail["term"] or "undated",
              scenario_id="structured_subplans",run_id=detail["schema"],evidence_type="real_partial",
              coverage={k:v for k,v in detail.items() if type(v) is int},status="reference_only",
              blocker="text_conditions_require_review",artifact_path=stanford.relative_to(BASE.parent).as_posix())
    snapshot=BASE/"catalogs"/"pathways"/"audit"/"coverage.json"
    census=json.loads(snapshot.read_text("utf-8"))
    for x in census["institutions"]:
        yield row(school_id=x["school_id"],term=x["directory_term"] or "undated",
                  scenario_id="unique_program_reach",run_id=census["schema"],evidence_type="real_partial",
                  coverage={k:v for k,v in x.items() if k not in ("school_id","directory_term")},
                  status="reference_only",blocker="not_a_graduation_or_enrollment_check",
                  artifact_path=snapshot.relative_to(BASE.parent).as_posix())
    cards={}
    for x in conflict_cards():
        cards.setdefault(x["school_id"],[]).append(x)
    for key,entries in sorted(cards.items()):
        yield row(school_id=key,term="2026-fall",scenario_id="administrative_overlap_rules",
                  run_id="20261220-conflict",evidence_type="real_partial",
                  coverage=dict(layers=[x["layer"] for x in entries],effects=[x["effect"] for x in entries]),
                  status="unverified" if all(x["layer"]=="gap" for x in entries) else "reference_only",
                  blocker="no_case_approval",artifact_path="university/policies/conflict_rules.json")
    for src in sorted((BASE/"catalogs"/"pathways"/"branches"/"data").glob("*/coverage.json")):
        x=json.loads(src.read_text("utf-8"))
        yield row(school_id=x["school_id"],term=x["edition"],scenario_id="degree_branches",
                  run_id=x["schema"],evidence_type="real_partial",status="reference_only",
                  coverage={k:v for k,v in x.items() if type(v) is int},
                  blocker="not_all_directions_confirmed",artifact_path=src.relative_to(BASE.parent).as_posix())
    for f in sorted((BASE/"policies"/"enrollment-fall").glob("*.edu.json")):
        yield row(school_id=f.stem,term="2026-fall",scenario_id="published_eligibility",
                  evidence_type="real_partial",coverage=eligibility_summary(f.stem),run_id="access-fall-v1",
                  status="reference_only",blocker="no_individual_authorization",
                  artifact_path=f.relative_to(BASE.parent).as_posix())
    for src in sorted((BASE/"catalogs"/"pathways"/"data").glob("*/coverage.json")):
        x=json.loads(src.read_text("utf-8"))
        yield row(school_id=x["school_id"],term=x["term"] or "undated",scenario_id="native_programs",
                  run_id=x["schema"],evidence_type="real_partial",status="reference_only",
                  coverage={k:v for k,v in x.items() if type(v) is int or k=="scopes"},
                  blocker="context_not_fully_audited_degree_coverage",
                  artifact_path=src.relative_to(BASE.parent).as_posix())
    path=BASE/"illinois"/"registry.json"
    raw=json.loads(path.read_text("utf-8"))
    for label,unit in raw["units"].items():
        yield row(school_id="illinois.edu",term="2026-fall",scenario_id="third_term_"+label,
                  run_id=raw["id"]+"-registered",evidence_type="public_simulation",status="registered",
                  N=unit["N"],coverage=unit,blocker="synthetic_demand_partial_credits",
                  artifact_path="university/illinois/registry.json")
    for name in ("capture","locations"):
        trial=json.loads((BASE/"trials"/(name+".json")).read_text("utf-8"))
        from .trials.registry import schools
        for key in (schools("development") if name=="capture" else ["illinois.edu"]):
            yield row(school_id=key,term="2026-fall",scenario_id="registered_"+name,
                      run_id=trial["id"],evidence_type="synthetic",status="registered",
                      blocker="development_only",artifact_path="university/trials/"+name+".json")


def records():
    yield from historic()
    yield from supplements()
    for raw in calendars():
        yield row(**{**raw, "run_id":raw["run_id"]+"-scheduling-2"})
    for raw in populations():
        yield row(**raw)
    for raw in supplemental_progress():
        yield row(**raw)
    for raw in study_plans():
        yield row(**raw)
    for raw in trial_registry():
        yield row(**raw)
    for raw in campus_sources():
        yield row(**raw)
    for raw in marginal_sources():
        yield row(**raw)
    for raw in timed_evidence():
        yield row(**raw)
    for raw in travel_evidence():
        yield row(**raw)
    yield row(school_id="northwestern.edu",term="2026-fall",scenario_id="department_program_links",
              run_id="northwestern-5040-v1",evidence_type="real_partial",coverage=northwestern_summary(),
              status="reference_only",blocker="incomplete_clock_and_eligibility",
              artifact_path="university/policies/NORTHWESTERN.md")
    for raw in offering_index():
        yield row(**raw)
    for raw in linked_curricula():
        yield row(**raw)
    for raw in engineering_cohorts():
        yield row(**raw)
    for raw in transition_sources():
        yield row(**raw)
    for raw in tufts_offerings():
        yield row(**raw)
    rice=rice_summary()
    yield row(school_id=rice["school_id"],term=rice["term"],scenario_id="public_mixed_offerings",
              evidence_type="real_partial",run_id="rice-202710-v1",coverage=rice,status="reference_only",
              blocker="mixed_levels_no_inferred_eligibility_or_room",
              artifact_path="university/policies/rice-fall/index.json")
    for subject in ("CMOR","ECON","COMP"):
        yield row(school_id="rice.edu",term="2026-fall",scenario_id="group_limits_"+subject,
                  run_id="rice-202710-detail-v1",evidence_type="real_partial",coverage=rice_details(subject),
                  status="reference_only",blocker="shared_maximum_not_remaining_seats_or_entitlement",
                  artifact_path=f"university/policies/rice-cases/{subject}.json")
    res={r["ref"]:r["reserved"] for r in rice_reservations() if r["reserved"] is not None}
    yield row(school_id="rice.edu",term="2026-fall",scenario_id="matriculant_reserves",
              run_id="rice-202710-reservations",evidence_type="real_partial",coverage=res,
              status="reference_only",blocker="no_individual_entitlement_or_release_time",
              artifact_path="university/policies/rice-reservations.json")
    yield row(school_id="gatech.edu",term="2026-fall",scenario_id="lecture_studio_pairs",
              run_id="atlanta-math-20261220",evidence_type="real_partial",coverage=atlanta_summary(),
              status="reference_only",blocker="av_seating_not_enrollment_limits",
              artifact_path="university/policies/ATLANTA.md")
    for raw in counterexamples():
        yield row(**raw)
    for raw in load_contrasts():
        yield row(**raw)
    for raw in minority_test():
        yield row(**raw)
    for raw in diagnostics():
        yield row(**raw)
    for raw in posthoc():
        yield row(**raw)
    for raw in location_results():
        yield row(**raw)
    for raw in simulated_public():
        yield row(**raw)
    for raw in continuity():
        yield row(**raw)
    for raw in nominal_scale():
        yield row(**raw)
    for raw in redesign_scale():
        yield row(**raw)
    for raw in faculty_sources():
        yield row(**raw)
    for raw in preparedness():
        yield row(**raw)
    for raw in course_components():
        yield row(**raw)
    for raw in yale_catalog():
        yield row(**raw)
    for module in (illinois_profile, yale_majors, umich_staff, umich_enrollment, utexas, penn, ucla_profile, departments,
                   dartmouth, brown, chicago, georgetown, scale_balance, boston, dplan, mit_classes, michigan,
                   michigan_classes, department_plans, class_statistics, intake, expansion,
                   viterbi, cumulative, emory, brown_enrollment, brown_progression, jhu_i3, usc,
                   usc_cases, usc_census, grainger, term_tables, e12, michigan_pair, wharton_sections,
                   reserve, wharton, mit_ocw, course_cases, unc_activity, evidence_union, unc_supervision,
                   callup, northwestern_enrollment, cornell_cohort, emory_degrees, expanded_degrees,
                   san_diego, usc_campus, brown_overlap, irvine_ease, tassels, viterbi26,
                   vanderbilt, usc_dialogs, reach3_degrees, usc_focus, usc_crosswalk,
                   wisconsin_figs, wisconsin_history, bc_pairs, level_audit, duke, bc_current, fig_design,
                   madison_rooms, fig_scores, duke_focus, virginia, reach4_degrees, bu_teams, usc_witnesses,
                   fig_reassignments, usc_partitions, boston_spaces, annarbor, yale_studies,
                   berkeley_bio, hopkins_shuttle, tufts_pathways, reach5_degrees, fig_times,
                   hopkins_cs, berkeley_physics, hopkins, hopkins_rooms, berkeley_data, berkeley_eecs,
                   hopkins_rules, homewood, dornsife_pathways, hopkins_map, virginia_engagements, virginia_space,
                   dornsife_fall, reach6_degrees, hopkins_links, rest_ledger, homewood_scores,
                   homewood_review, berkeley_chem, berkeley_load, hopkins_coreqs,
                   hopkins_foundation, harvard_requirements, umich_audit, semester_ledger,
                   diagram_grid, illinois_connections, berkeley_credit, diagram_results, continuity_grid,
                   torrey_math, madison_fig, gatech_standing, gatech_credit, florida_load, uiuc_curriculum,
                   reach7_degrees, berkeley_space, equity_ledger, ise_grid,
                   berkeley_joint, berkeley_enrollment, wisconsin_credits, penn_curricula, torrey_testing,
                   torrey_enrollment, wisconsin_colleges, wisconsin_faculty, transfer_ledger, room_grid,
                   ucsd_reviews, torrey_classes, torrey_exams, cornell_curricula,
                   ise_ledger, ucsd_college, lsa_curricula, berkeley_math, berkeley_windows, wake_standing,
                   reach8_degrees, vanderbilt_flow, tufts_program, ise_rooms, princeton_curricula,
                   berkeley_econ, berkeley_staff, bu_engineering, bu_bme,
                   chicago_schedules, cornell_standing, berkeley_catalog, band_grid,
                   recovery_ledger, cds_entry, cds_more, berkeley_requirements, berkeley_exams, ucla_curricula,
                   reach9_degrees, berkeley_college, berkeley_extension,
                   berkeley_paths, berkeley_gateway, berkeley_booking, reserve_grid, westwood_load,
                   berkeley_econ_current, berkeley_econ_bounds, berkeley_econ_paths,
                   berkeley_discussions, berkeley_math_dates, westwood_clock, econ_grid,
                   berkeley_physics_links, berkeley_table44, westwood_dates,
                   berkeley_econ_pairs, college_units, nd_engineering, econ_ledger,
                   berkeley_capacity, berkeley_course_load, berkeley_econ_dates, washu_term,
                   econ_follow, band_ledger, reserve_ledger, protect_ledger, berkeley_alternative,
                   marshall, marshall_fall, berkeley_econ_history,
                   color_ledger, drama, berkeley_joint_courses, berkeley_econ_finals, berkeley_econ_match,
                   cancel_ledger, thornton, reach10_degrees, cmu_units, cmu_entry, emory_term,
                   berkeley_engineering, berkeley_machine_structures, berkeley_cbtf, berkeley_room_audit,
                   berkeley_cbtf_bound, uva_education, abet_class, gss_support, fleet_ledger, headroom_ledger,
                   portfolio_ledger, burden_ledger, uva_engineering, uva_chemical,
                   virginia_engineering, virginia_link, virginia_arts, uva_math, uva_architecture,
                   reach11_degrees, virginia_assistance, chicago_entry, austin, austin_notes,
                   guard_ledger, tandon, tandon_cohort, hopkins_cs_census,
                   uva_register, austin_cns, austin_rotation, uva_pairs,
                   virginia_register, harvard_seas, rice_abet, hopkins_roles, hopkins_census,
                   austin_neuro, austin_hb, austin_revisions, ut_occupancy, ut_moody,
                   usc_media, usc_price, columbia_years, penn_recitations, austin_cs312, austin_chemistry,
                   retime_ledger, reach12_degrees, smtd_paths, brown_roles, brown_labs,
                   austin_tip, austin_finals, austin_lab_index, austin_updates, days_ledger,
                   pittsburgh_paths, duke_roles, hoya_links, nd_acms, nd_support_paths,
                   austin_signature, austin_events, austin_documents, austin_ugs_dates,
                   austin_exceptions, austin_bio_flex, austin_enrollment, ta_guides, section_roles,
                   neuro_ledger, access_registry, coordinated, coordinated_scale,
                   aggregation_study, measure_ledger, champaign_ledger,
                   bounds_ledger, capacity_study, room_ledger, teaching, paired_rooms,
                   nashville_paths, reach13_degrees, historical_rejections,
                   registration_observations, placement_ledger, priced_rooms,
                   witnessed_rehearsal, rank_selection, communication_pilot,
                   linked_waitlists, room_moves, institutional_disruptions,
                   brown_room_calendar, campus_continuity, ithaca_registration,
                   online_study, reach14_degrees, fresh_study, cornell_clocks,
                   repair_frontier, berkeley_events, readonly_study, archive_screen,
                   ithaca_baskets, reach15_degrees, reach15_evidence, new_offerings_study,
                   welfare_study,
                   atlanta_displays, atlanta_honors,
                   ithaca_refinement, usc_windows,
                   historical_mit, atlanta_oscar,
                   duty_progress, atlanta_exams,
                   studio_windows,
                   connected_offerings_study, duty_expansion_progress, illinois_assessments,
                   calendar_windows,
                   duty_envelope_progress, ross_bba,
                   umich_winter, illinois_exams,
                   faculty_cut_progress, advance_progress,
                   seminar_requests, calendar_routing_progress,
                   physical_changes_progress,
                   calendar_diagnosis_progress, bu_calendar,
                   weight_results, pathway_recovery, reach16_degrees,
                   conditional_groups_progress, nd_moreau,
                   protected_clocks_progress,
                   calendar_comfort_progress,
                   request_irvine, request_example,
                   cluster_results,
                   request_channels,
                   teaching_load,
                   election_summary,
                   moody_interruption,
                   neuro_follow,
                   linked_followup,
                   irvine_archive,
                   berkeley_choices,
                   uc_access,
                   ut_events,
                   major_access,
                   berkeley_transfer,
                   penn_pgs,
                   ut_residual,
                   seminar_intakes, historic_bid_rows,
                   ut_mobility,
                   ut_exam_sources,
                   rice_section_counts,
                   ut_checked_receipts,
                   cornell_merged_slots,
                   ut_assessments,
                   ut_readiness):
        for raw in module.progress_rows():
            yield row(**raw)
    for raw in usc_dialogs.progress_rows("core"):
        yield row(**dict(raw,artifact_path="university/policies/USC_CORE.md"))
    for raw in usc_dialogs.progress_rows("writing"):
        yield row(**dict(raw,artifact_path="university/policies/USC_WRITING.md"))
    for raw in fig_scores.registered_followup():
        yield row(**raw)
    for raw in fig_reassignments.scheduled_days():
        yield row(**raw)
    for raw in fig_rest.registered():
        yield row(**raw)
    for raw in evidence_union.progress_rows("campus"):
        yield row(**raw)
    # The target population is a research question, never a synthetic denominator.
    for s in population():
        for scenario in scenarios():
            yield row(school_id=s["domain"], term=SPEC["term"], scenario_id=scenario,
                      run_id="evidence-gap-v1", evidence_type="real_full", status="unverified",
                      blocker="unsealed_term_no_complete_requests_staff_rooms_or_seats",
                      artifact_path="university/campus/PROTOCOL.md")
    folder = BASE / "records"
    for file in sorted(folder.glob("*.jsonl")):
        for value in file.read_text(encoding="utf8").splitlines():
            yield row(**json.loads(value))


def render():
    seen = set()
    lines = []
    for item in records():
        key = tuple(item[k] for k in HEADERS[:5])
        if key in seen or not all(key):
            raise ValueError(f"Incomplete or duplicate run {key}")
        seen.add(key)
        lines.append(json.dumps(item, ensure_ascii=False, separators=(",",":")))
    return "\n".join(lines) + "\n"


def spreadsheet(output,path):
    from .reports import export_book
    sheets={}
    for label,title in (("real_full","真实全校待核验"),("real_partial","局部和公开事实"),
                        ("public_simulation","基于公开数据的仿真"),("synthetic","合成压力测试")):
        rows=[["学校","学期","场景","运行编号","证据","冻结人数","完整分配","硬违规",
               "真实达标","学生峰值P95","教师峰值P95","受损","恢复","新增失配","求解秒",
               "状态","未通过或未验证原因","证据文件","覆盖字段"]]
        for record in map(json.loads,output.splitlines()):
            if record["evidence_type"]==label:
                rows.append([record[k] for k in HEADERS[:5]+HEADERS[6:]]+
                            [json.dumps(record["coverage"],ensure_ascii=False,separators=(",",":"))
                             if record["coverage"] is not None else None])
        sheets[title]=rows
    if sum(len(x)-1 for x in sheets.values())!=len(output.splitlines()):
        raise ValueError("Unknown evidence category")
    export_book(path,sheets)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    parser.add_argument("--xlsx",type=Path)
    from . import ledger
    args = parser.parse_args()
    output = render()
    if args.check:
        ledger.compare(output)
    else:
        ledger.write(output)
        ledger.compare(output)
    print(len(output.splitlines()), "rows")
    if args.xlsx:
        spreadsheet(output,args.xlsx)
