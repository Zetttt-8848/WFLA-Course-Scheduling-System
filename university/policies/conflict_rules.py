"""Review administrative rules for a known pairwise overlap.

No transition here authorizes enrollment or clears a collision. Several source
scopes can apply simultaneously. The caller must verify that each applies.
"""
from collections import Counter
import json
from pathlib import Path
from urllib.parse import urlsplit

from . import _iso


DATA = Path(__file__).with_name("conflict_rules.json")
LAYERS = {
    "allocator": {"sectioning"},
    "policy": {"prohibited", "petition", "conditional", "resolve_conflicts"},
    "system": {"permits", "registration_error", "conditional"},
    "waitlist": {"blocks_promotion", "resolve_after_promotion",
                 "conditional_promotion", "join_allowed"},
    "advice": {"avoid"},
    "gap": {"unknown"},
}
PREDICATES = {
    None, "degree_exception", "cmu_examples", "short_or_flexible",
    "usually_rejected_above", "either_allows", "irregular_component",
}


def records(school_id=None):
    """Return independent source cards. A gap cites context only."""
    data = json.loads(DATA.read_text("utf-8"))
    version = _iso(data["version"])
    result = []
    for row in data["records"]:
        school = row["school_id"]
        if (not all(row[k] for k in ("school_id", "sources", "scope", "locator",
                                    "note", "edition"))
                or row["effect"] not in LAYERS[row["layer"]]
                or row.get("condition") not in PREDICATES):
            raise ValueError("Incomplete time-conflict evidence")
        for url in row["sources"]:
            link = urlsplit(url)
            if (link.scheme != "https" or not link.hostname or link.username
                    or not ("." + link.hostname).endswith("." + school)):
                raise ValueError("Expected an official school link")
        if school_id is None or school_id == school:
            result.append(dict(row, version=version, review_target=data["review_target"]))
    if not result:
        raise KeyError(school_id)
    return result


def _checks(row, minutes, *, class_code, senior, nonstandard, either_allows,
            irregular, flexible_lab, business_days):
    flags = []
    cond = row.get("condition")
    ref = row.get("reference_minutes")
    if cond == "cmu_examples":
        if class_code is None:
            flags.append("verify_senior_class_code")
        elif class_code not in row["allowed_class_codes"]:
            flags.append("outside_ug_request_standing")
        if minutes < ref and nonstandard is True:
            flags.append("short_nonstandard_example")
        elif minutes < ref and nonstandard is None:
            flags.append("verify_nonstandard_schedule")
        else:
            flags.append("outside_short_example")
        flags.append("check_final_year_primary_requirements_without_substitutes")
    elif cond == "degree_exception":
        flags.append("verify_course_waiver")
        if senior is False:
            flags.append("outside_senior_degree_route")
        else:
            flags.append("verify_senior_degree_necessity_and_last_opportunity")
    elif cond == "short_or_flexible":
        if minutes <= ref:
            flags.append("within_short_request_threshold")
        elif flexible_lab is True:
            flags.append("check_flexible_lab_or_studio_exception")
        elif flexible_lab is None:
            flags.append("verify_flexible_lab_or_studio")
        else:
            flags.append("outside_listed_routes")
    elif cond == "usually_rejected_above":
        flags.append("usually_rejected" if minutes > ref else "petition_still_required")
    elif cond == "either_allows":
        if either_allows is False:
            flags.append("neither_section_allows")
        elif either_allows is None:
            flags.append("verify_overlap_settings")
        elif row["layer"] == "system":
            flags.append("confirmation_required")
        else:
            flags.append("check_automatic_or_manual_waitlist")
    elif cond == "irregular_component":
        if irregular is False:
            flags.append("no_irregular_component")
        elif irregular is None:
            flags.append("verify_irregular_component")
    if "lead_type" in row:
        if business_days is None:
            flags.append("check_local_deadline")
        elif business_days < row["lead_business_days"]:
            flags.append("below_recommended_lead" if row["lead_type"].startswith("advisory")
                         else "below_required_lead")
    return flags


def review(school_id, minutes, *, class_code=None, senior=None, nonstandard=None,
           either_allows=None, irregular=None, flexible_lab=None, business_days=None):
    """Review one confirmed meeting overlap in whole minutes, all scopes side by side.

    For an exam use only the cited wording. No exam conditions are inferred here.
    Optional booleans represent facts known for this pair, not defaults. A class
    code is the school's own undergraduate standing code, never elapsed years.
    """
    if type(minutes) is not int or not 0 <= minutes <= 1440:
        raise ValueError("Expected one same-day overlap in whole minutes")
    if business_days is not None and (type(business_days) is not int or business_days < 0):
        raise ValueError("Expected remaining business days")
    if class_code is not None and (not isinstance(class_code, str) or not class_code.strip()):
        raise ValueError("Expected a published class code string")
    for value in (senior, nonstandard, either_allows, irregular, flexible_lab):
        if value is not None and type(value) is not bool:
            raise ValueError("Supply booleans or None")
    cards = records(school_id)
    if school_id is None:
        raise KeyError(school_id)
    return {
        "school_id": school_id, "minutes": minutes, "hard_conflict": minutes > 0,
        "eligibility_verified": None, "seat_available": None,
        "cards": [
            dict(row, checks=_checks(
                row, minutes, class_code=class_code, senior=senior,
                nonstandard=nonstandard, either_allows=either_allows,
                irregular=irregular, flexible_lab=flexible_lab, business_days=business_days,
            ))
            for row in cards if minutes > 0
        ],
    }


def summarize():
    rows = records()
    return {
        "school_ids": len({r["school_id"] for r in rows}),
        "schools_with_conflict_evidence": len({r["school_id"] for r in rows
                                              if r["layer"] != "gap"}),
        "cards": len(rows),
        "layers": dict(Counter(r["layer"] for r in rows)),
        "official_urls": len({url for r in rows for url in r["sources"]}),
        "edition_unspecified": sum(r["edition"] == "未标适用学期" for r in rows),
    }


if __name__ == "__main__":
    print(json.dumps(summarize(), indent=2))
