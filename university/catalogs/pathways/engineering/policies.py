"""Selected engineering advising rules, with no roster, eligibility or seat assumptions."""
from __future__ import annotations

from itertools import product
from collections import Counter

from ...verify import require

CORNELL = "cornell.edu"
TUFTS = "tufts.edu"
VUSE = "vanderbilt.edu"

DUFFIELD = {
    "source": "affiliation", "field": "Exploring Majors",
    "first_year_incoming": "unaffiliated", "external_transfer": "affiliated",
    "application": {"when": "upon_meeting_major_criteria", "before_semester": 5},
    "source_cohort": "handbook", "cohort_label": "Fall 2026", "basis": "entry_term",
    "flowchart_exception_but_linked": "Independent Major",
}

TUFTS_RULES = {
    "source": "rules", "basis": "anticipated_graduation_year_at_matriculation",
    "newer_sheet": "approved_listed_with_form", "older_than_matriculation": "unavailable",
    "intro_computing": [
        {"last_sheet": 2028, "options": ["ES2", "CS11"],
         "petition": "SOE-Engineering_or_SOE-Computing_after_CS10_placement_or_retired_ES2_exemption"},
        {"first_sheet": 2029, "options": ["ES2", "CS10"],
         "petition": "CS11_after_placement"},
    ],
    "intro_engineering": {"first_year_only": "EN1",
                          "transfer_or_unmet_in_first_year": "petition_SOE-Engineering"},
    "foundations": {"first_year_only": "EN3", "entry_on_or_after": "Fall 2026",
                    "petition_populations": ["transfer", "earlier_entry_new_sheet_requiring_EN3"],
                    "petition_options": ["ES85", "TML14/ENT14", "TML10/ENT10", "TML15/ENT15", "ACL13"],
                    "ACL13": "when_completed_in_first_year"},
}

VUSE_RULES = {
    "source": "incoming", "term": "Fall 2026", "audience": "incoming_first_year_engineering",
    "field": "Introduction to Engineering modules Q2-Q5, registration waitlist Q1, sample fall curriculum",
    "requirement": {"timing": "first_semester", "modules": ["ES 1401", "ES 1402", "ES 1403"],
                    "successive_weeks": [5, 5, 5], "single_transaction": True,
                    "pilot": "ES 1404", "pilot_duration": "full_semester",
                    "no_path_change_after_class_count": 2},
    "components": {"all_seats_required": True, "waitlist_suffices": False,
                   "lecture_must_include_corresponding_discussion_when_present": True},
    "sample_chemistry": {"components": [["CHEM 1601", "lecture", 3], ["CHEM 1601", "discussion", 0],
                                        ["CHEM 1601L", "lab", 1]],
                         "exception": "AP_Chemistry_5_advising_for_substitute"},
    "primary_major_change": {"class_of": 2030, "within_school_from": "2027-03-01"},
}
POLICIES = {CORNELL: DUFFIELD, TUFTS: TUFTS_RULES, VUSE: VUSE_RULES}


def listed_computing(sheet_year):
    """Return only the normal options for a chosen Tufts degree sheet."""
    if sheet_year is None:
        return None
    require(type(sheet_year) is int and 2026 <= sheet_year <= 2030, "outside observed sheet years")
    record, = [r for r in TUFTS_RULES["intro_computing"] if r.get("first_sheet", 0) <= sheet_year
               <= r.get("last_sheet", 9999)]
    return tuple(record["options"])


def introduction(selected, *, previous=None, after_two_classes=None):
    """Check only the VUSE introduction package. The input describes a single proposed cart.

    Each selected course maps to 'seat', 'waitlist', or 'unknown'. A cart's unlisted
    codes are absent. The code does not confirm that a nominal seat is available.
    """
    rule = VUSE_RULES["requirement"]
    bundles = {"modules": set(rule["modules"]), "pilot": {rule["pilot"]}}
    require(isinstance(selected, dict) and set(selected) <= set.union(*bundles.values()), "unexpected code")
    require(set(selected.values()) <= {"seat", "waitlist", "unknown"}, "invalid status")
    require(previous is None or previous in bundles, "unknown path")
    require(after_two_classes is None or type(after_two_classes) is bool, "invalid timing")
    route = next((k for k, b in bundles.items() if b == set(selected)), None)
    if route is None:
        return "incorrect_package"
    if previous is not None and previous != route and after_two_classes is True:
        return "late_change"
    if "waitlist" in selected.values():
        return "seat_missing"
    if "unknown" in selected.values() or (previous is not None and previous != route and after_two_classes is None):
        return "unverified"
    return "package_only"


def cart_cases():
    """Enumerate package states, with no change request. These are not observations."""
    rule = VUSE_RULES["requirement"]
    codes = [*rule["modules"], rule["pilot"]]
    return dict(Counter(
        introduction({code: state for code, state in zip(codes, row) if state is not None})
        for row in product((None, "seat", "waitlist", "unknown"), repeat=len(codes))
    ))
