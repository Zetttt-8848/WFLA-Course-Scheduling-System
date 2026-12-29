"""Review one Moreau neighborhood and optional dated commitments without inventing seats.

This is an advising screen. It cannot award a place or override a NOVO corequisite.
"""
from __future__ import annotations

from datetime import date

from .review import build_groups, campus_time, classify, overlap, require


def tag_for_member(x, member):
    """A matching published housing string is a clue, never proof of registration."""
    if type(member) is not str or not member.strip():
        return None
    found = [g["tag"] for g in x["groups"] if member in g["members"]]
    return found[0] if len(found) == 1 else None


def labels(x):
    by_id = {}
    for g in x["groups"]:
        for i, weekday, start, end in g["rows"]:
            require(i not in by_id, "Duplicate section")
            possible = [h["tag"] for h in x["groups"] if h["heading"][0] <= i <= h["heading"][1]]
            by_id[i] = dict(detail=g["tag"], heading=possible, weekday=weekday,
                            start=start, end=end, agreed=possible == [g["tag"]])
    return by_id


def _commitment(row):
    require(isinstance(row, (list, tuple)) and len(row) == 3 and type(row[0]) is str,
            "Supply each local commitment as [YYYY-MM-DD, HH:MM, HH:MM]")
    day, a, b = row
    require(day == date.fromisoformat(day).isoformat(), "Expected a full date")
    start, end = campus_time(day, a), campus_time(day, b)
    require(start < end, "A fixed commitment must end after it begins on the same day")
    return start, end


def screen_route(x, admission, *, tag=None, member=None, commitments=(), gap_minutes=0):
    """One weekly section may fail on a single date.

    Tags must be supplied independently of residence. A disagreement stays unresolved.
    A travel buffer is an explicit symmetric sensitivity, never a waiver or a hard campus rule.
    """
    require(type(gap_minutes) is int and 0 <= gap_minutes < 1440, "Use a nonnegative minute buffer")
    require(isinstance(commitments, (list, tuple)), "Supply booked dates explicitly")
    intervals = [_commitment(c) for c in commitments]
    role = classify(admission)
    link = tag_for_member(x, member)
    result = dict(admission=role, tag=tag, listed_neighborhood=link, screening=None,
                  dates_supplied=len(intervals), gap_minutes=gap_minutes, agreed_candidates=[],
                  disputed_candidates=[], blocked=[], outside=[], available_seats=None,
                  booking=None, final_eligibility=None)
    if role["mor10101"] == "exempt":
        result["screening"] = "transfer_exemption"
        return result
    if role["mor10101"] == "check_agreement":
        result["screening"] = "check_cooperative_agreement"
        return result
    if role["mor10101"] == "review":
        result["screening"] = "unknown_admission"
        return result
    if tag is None or tag not in {g["tag"] for g in x["groups"]}:
        result["screening"] = "check_preassigned_tag"
        return result
    if member is not None and link != tag:
        result["screening"] = "check_membership"
        return result
    partner = admission == "holy_cross_gateway_first_year"
    if partner and tag != tag_for_member(x, "Holy Cross Gateway program"):
        result["screening"] = "check_partner_tag"
        return result
    if partner and member is not None and member != "Holy Cross Gateway program":
        result["screening"] = "check_admission_with_partner"
        return result
    if member == "Holy Cross Gateway program" and not partner:
        result["screening"] = "check_admission_with_partner"
        return result
    metadata, dated = build_groups(x)
    require(metadata["details"] == len(dated), "Review section count")
    for i, info in labels(x).items():
        if tag not in [info["detail"], *info["heading"]]:
            result["outside"].append(i)
            continue
        blocked = [j for j, (start, end) in enumerate(intervals, 1)
                   if any(overlap((start-gap_minutes, end+gap_minutes), event) for event in dated[i])]
        if blocked:
            result["blocked"].append(dict(section=i, commitments=blocked, agreed=info["agreed"]))
        elif info["agreed"]:
            result["agreed_candidates"].append(i)
        else:
            result["disputed_candidates"].append(i)
    result["screening"] = ("partner_confirmation_needed" if partner else
                           "clock_candidates_only" if result["agreed_candidates"] else
                           "advisor_review_needed")
    return result


def writing_rules(extra, *, advanced_writing_credit=None):
    """First-year structure only. No double counting of a single USEM seat or its credits."""
    rule = extra["academic_context"]
    require(advanced_writing_credit is None or type(advanced_writing_credit) is bool,
            "An accepted credit must be confirmed")
    answer = dict(usem_year=1, possible_shared_areas=rule["usem_possible_other_core"],
                  accepted_advanced_writing_credit=advanced_writing_credit, second=None,
                  known_order=None, timetable=None)
    if advanced_writing_credit is not None:
        if advanced_writing_credit:
            answer["second"] = dict(attribute=rule["writing_with_accepted_advanced_credit"],
                                    first_year_required=rule["writ_must_be_in_first_year"])
        else:
            answer["second"] = dict(one_of=rule["writing_courses"], first_year_required=True,
                                    dated_outside_minutes=None,
                                    wr13200_off_campus_hours=rule["wr13200_off_campus_hours"])
            answer["known_order"] = "either_order"
    return answer
