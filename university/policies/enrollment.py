"""Department-specific Fall 2026 enrollment evidence and conservative review prompts."""
from __future__ import annotations

from datetime import datetime
import json
from pathlib import Path

from . import _clock, _days
from .enrollment_sources import URLS

DATA = Path(__file__).with_name("enrollment-fall")


def metadata(school):
    if school not in URLS:
        raise KeyError(school)
    result = json.loads((DATA / (school + ".json")).read_text("utf8"))
    if (result["term"] != "2026-fall" or result["school_id"] != school or
            {k: v["url"] for k, v in result["sources"].items()} != URLS[school]):
        raise ValueError("Unrecognized department source")
    return result


def sections(school):
    """Department line items. A missing section number never becomes an invented CRN."""
    data = metadata(school)
    lookup = {(r["course"], r["section"]): r for r in data["rows"]}
    if len(lookup) != len(data["rows"]):
        raise ValueError("Ambiguous department row")
    for r in data["rows"]:
        for days, start, end in r["slots"]:
            _days(days)
            _clock(start, end)
        if r.get("term_limit") == 9999 and r["section_max"] is not None:
            raise ValueError("Atypical limit requires review")
        if r.get("relation"):
            target = lookup.get((r["course"], r["linked_section"]))
            r["target_ref"] = target["ref"] if target else None
            if target is None:
                state = "unresolved_target"
            elif ((r["relation"] == "requires_lecture" and target["type"] == "recitation") or
                  (r["relation"] == "requires_recitation" and target["type"] != "recitation") or
                  (target["linked_section"] == r["section"] and
                   target["relation"] == r["relation"] == "requires_lecture")):
                state = "contradictory_role"
            elif r["relation"] == "recitation_for" and r["type"] != "recitation":
                state = "unconfirmed_role"
            elif target["linked_section"] == r["section"] and {
                    target["relation"], r["relation"]} == {"requires_lecture", "requires_recitation"}:
                state = "reciprocal"
            else:
                state = "one_way"
            r["link_status"] = state
        yield dict(r, school_id=school, term=data["term"], version=data["version"],
                   source=data["sources"]["fall"]["url"], first=None, last=None)


def review(school, course, section=None, *, programs=None, standing=None, level=None,
           completed=None, permission=None, plan_assigned=None, waitlisted_at=None,
           booked_at=None):
    """Test only stated conditions on anonymous hypothetical attributes, never admit a student.

    Times are local naïve datetimes. The deadline check is conditional on a full
    class and a request for major priority. Unit totals and actual seats are unknown.
    """
    if isinstance(programs, str) or isinstance(completed, str):
        raise ValueError("Supply a sequence of codes")
    if level not in (None, "UG", "G"):
        raise ValueError("Use UG, G or None")
    matches = [r for r in sections(school) if r["course"] == course and r["section"] == section]
    if len(matches) != 1:
        raise KeyError((course, section))
    r = matches[0]
    flags = []
    allowed = r.get("declared_programs")
    if allowed:
        if programs is None:
            flags.append("verify_program")
        elif not set(allowed).intersection(programs):
            flags.append("major_exception_review" if school == "ucsd.edu" else "program_not_listed")
    if level and r.get("audience") in ("UG", "G") and r["audience"] != level:
        flags.append("wrong_version" if r.get("coscheduled") else "level_review")
    if r.get("first_year_standing"):
        if standing is None:
            flags.append("verify_first_year_status")
        elif standing != "first_year":
            flags.append("standing_mismatch")
    if r.get("approval_flag") and permission is not True:
        flags.append("permission_review")
    if r.get("department_check"):
        flags.append("department_review")
    if r.get("preassigned") and plan_assigned is not True:
        flags.append("requires_department_plan")
    missing = []
    if school == "ucsd.edu":
        clauses = r["prerequisite_clauses"]
        if clauses is None or clauses and completed is None:
            flags.append("prerequisite_review")
        elif clauses:
            missing = [c for c in clauses if not set(c).intersection(completed)]
            if missing:
                flags.append("prerequisite_or_exception_needed")
        if r["credit_notice"]:
            flags.append("credit_overlap_review")
        if r["coscheduled"]:
            flags.append("same_level_version_only")
        if r["priority_programs"]:
            if programs is None:
                flags.append("priority_program_unknown")
            elif not set(programs).intersection(r["priority_programs"]):
                flags.append("regular_waitlist_route")
            else:
                for actual, field, code in ((waitlisted_at, "priority_waitlist_by", "late_priority_waitlist"),
                                            (booked_at, "priority_book_by", "priority_booking_expired")):
                    if actual is None:
                        flags.append("verify_" + field)
                    elif not isinstance(actual, datetime) or actual.tzinfo is not None:
                        raise ValueError("Use a local naïve datetime")
                    elif actual > datetime.fromisoformat(r[field]):
                        flags.append(code)
    if not r["slots"] or r.get("discussion_pending"):
        flags.append("incomplete_meeting_times")
    if r.get("link_status") not in (None, "reciprocal"):
        flags.append("component_link_review")
    if r.get("limit_review"):
        flags.append("capacity_review")
    return {"record": r, "checks": flags, "missing_clauses": missing,
            "eligibility_verified": None, "seat_available": None}


def summarize(school):
    rows = list(sections(school))
    return dict(school_id=school, lines=len(rows), courses=len({r["course"] for r in rows}),
                timed_lines=sum(bool(r["slots"]) for r in rows),
                timed_slots=sum(len(r["slots"]) for r in rows),
                ug_audience=sum(r["audience"] in ("UG", "UG/G") for r in rows),
                major_lists=sum(bool(r.get("declared_programs")) for r in rows),
                section_limit_candidates=sum(r.get("section_max") is not None for r in rows),
                approval_flags=sum(bool(r.get("approval_flag")) for r in rows),
                co_scheduled=sum(bool(r.get("coscheduled")) for r in rows),
                linked_labels=sum(bool(r.get("relation")) for r in rows),
                eligibility_verified=None, capacity_available=None)


if __name__ == "__main__":
    print(json.dumps([summarize(k) for k in URLS], indent=2))
